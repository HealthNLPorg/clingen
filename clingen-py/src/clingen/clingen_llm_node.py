import logging
from collections.abc import Iterable, Sequence
from functools import partial
from time import time
from typing import cast, Tuple, List
from datasets import Dataset
import pandas as pd

import torch
from transformers import pipeline
from transformers.pipelines.pt_utils import KeyDataset

from ctakes_pbj.type_system.ctakes_types import Segment, Sentence
from pbj_llm_tools.prompt_util import (
    few_shot_prompt,
    get_huggingface_prompt_builder,
    zero_shot_prompt,
)

from clingen.clingen_constants import MODEL_ID, MAX_NEW_TOKENS, HUGGINGFACE_TOKEN, EXAMPLES_FILE, BATCH_SIZE
from clingen.clingen_state import ClinGenState

logger = logging.getLogger(__name__)
# Get rid of warning:
# [transformers] Both `max_new_tokens` (=512) and `max_length`(=131072) seem to have been set. `max_new_tokens` will take precedence.
# I don't like doing this, but the message count is overwhelming.
logging.getLogger("transformers.generation.utils").setLevel(logging.ERROR)

class ClinGenLLMNode:
    def __init__(
            self,
            model_id: str = MODEL_ID,
            hf_token: str = HUGGINGFACE_TOKEN,
            use_cpu: bool = False,
            max_new_tokens: int = MAX_NEW_TOKENS,
            examples_file: str = EXAMPLES_FILE,
            examples: Sequence[tuple[str, str]] | None = None,
            sample_document: str | None = None,
            sample_answer: str | None = None) -> None:
        if examples_file is not None and examples is None:
            self.build_prompt = get_huggingface_prompt_builder(examples_file=examples_file,
                                                               sample_document=sample_document,
                                                               sample_answer=sample_answer,)
        elif examples_file is None and examples is not None:
            self.build_prompt = partial(few_shot_prompt, examples=examples)
        else:
            logger.info("No examples or examples file provided, using zero shot")
            self.build_prompt = zero_shot_prompt
        start = time()
        # Not passing     model_kwargs={"torch_dtype": torch.bfloat16},
        # Explicitly pass max_length=None to get rid of warning.  Didn't work.
        self.model_pipeline = pipeline("text-generation",
                                       model=model_id,
                                       model_kwargs={"dtype": torch.bfloat16},
                                       device_map="auto",
                                       max_new_tokens=max_new_tokens,
                                       )
        end = time()
        logger.info("Loading model took %d seconds", end - start)
        self.system_prompt = None

    def __call__(self, state: ClinGenState):
        self.system_prompt=state["clingen_prompt"]
        cas = state["cas"]
        sentences_io = []
        sentences=self.get_valid_sentences(cas)
        inputs = [sentence[1] for sentence in sentences]
        raw_output=self.process_inputs(inputs)
        for index, output in enumerate(raw_output):
            if output is not None and len(output) > 2:
                sentence = sentences[index]
                sentences_io.append((sentence[0], sentence[1], output))
        return { "sentences_io": sentences_io }

    def get_valid_sentences(self, cas) -> list[tuple[int, str]]:
        # if self.clingen_agent_workflow is None:
        #     raise ValueError("LangGraph workflow not initialized")
        sentences: List[Tuple[int, str]] = []
        for section in cas.select(Segment):
            section_id = getattr(section, "id", None)
            if isinstance(section_id, str) and not section_id.startswith("RELEVANT"):
                continue
            for section_sentence in cas.select_covered(Sentence, section):
                text = section_sentence.get_covered_text()
                if text is not None and len(text) >= 3:
                    sentences.append((section_sentence.begin, text))
        return sentences


    @staticmethod
    def __parse_raw_output(model_output) -> str:
        # Taken in part from https://huggingface.co/unsloth/Meta-Llama-3.1-8B-Instruct-bnb-4bit#use-with-transformers
        return model_output[0]["generated_text"].split("assistant")[-1].strip()

    def __apply_chat_template(self, prompted_messages: list[list[dict[str, str]]]) -> list[str]:
        if not hasattr(self.model_pipeline.tokenizer, "apply_chat_template"):
            raise NotImplementedError(f"{self.model_pipeline.tokenizer} missing apply_chat_template method")
        # Explicitly set clean_up_tokenization_spaces=False to get rid of "will be false" warning.
        result = self.model_pipeline.tokenizer.apply_chat_template(conversation=prompted_messages,
                                                                   tokenize=False,
                                                                   add_generation_prompt=False,
                                                                   truncate=True,
                                                                   clean_up_tokenization_spaces=False,)
        if isinstance(result, list) and all(map(lambda elem: isinstance(elem, str), result)):
            return cast(list[str], result)
        raise ValueError(f"Incorrect result type {type(result)}")

    def __format_to_chat_template(self, queries: Iterable[str]) -> list[str]:
        prompts = [
            [
                {str(k): str(v) for k, v in message_mapping.items()}
                for message_mapping in self.build_prompt(self.system_prompt, query)
            ]
            for query in queries
        ]
        return self.__apply_chat_template(prompts)

    def __predict(self, inputs: list[str]) -> Sequence[str]:
        dataframe = pd.DataFrame({"input": inputs})
        dataset = Dataset.from_pandas(dataframe)
        try:
            return [
                ClinGenLLMNode.__parse_raw_output(output)
                for output in self.model_pipeline(KeyDataset(dataset, "input"), batch_size=BATCH_SIZE)
            ]
        except Exception as e:
            raise ValueError(f"Ran into {e} processing the following sample {inputs}")

    def process_inputs(self, inputs: Iterable[str]) -> Sequence[str]:
        return self.__predict(self.__format_to_chat_template(inputs))
