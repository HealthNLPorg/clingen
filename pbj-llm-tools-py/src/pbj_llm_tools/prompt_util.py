import pathlib
import csv
import re
import logging
from collections.abc import Callable, Iterable, Mapping, Sequence
from itertools import chain

from pbj_llm_tools.char_util import decode_whitespace

logger = logging.getLogger(__name__)

Message = Mapping[str, str]


def few_shot_prompt(system_prompt: str, query: str, examples: Iterable[tuple[str, str]]) -> Sequence[Message]:
    def message_pair(ex_query: str, ex_answer: str) -> tuple[Message, ...]:
        return {"role": "user", "content": ex_query}, {
            "role": "assistant",
            "content": ex_answer,
        }

    few_shot_examples = chain.from_iterable(
        message_pair(ex_query=ex_query, ex_answer=ex_answer)
        for ex_query, ex_answer in examples
    )

    messages = [
        {"role": "system", "content": system_prompt},
        *few_shot_examples,
        {"role": "user", "content": query},
    ]
    return messages


def get_huggingface_prompt_builder(examples_file: str | None,
                                   sample_document: str | None,
                                   sample_answer: str | None) -> Callable[[str, str], Sequence[Message]]:
    def few_shot_with_examples(examples_it: Iterable[tuple[str, str]]) -> Callable[[str, str], Sequence[Message]]:
        def _few_shot_prompt(system_prompt: str, query: str) -> Sequence[Message]:
            return few_shot_prompt(
                system_prompt=system_prompt, query=query, examples=examples_it
            )

        return _few_shot_prompt

    if examples_file is not None:
        examples = get_examples(examples_file)
        if len(examples) > 0:
            return few_shot_with_examples(examples_it=examples)

        else:
            raise ValueError("Empty examples file")

            return empty_prompt
    elif sample_document is not None and sample_answer is not None:
        example = get_document_level_example(sample_document, sample_answer)
        if all(len(ex) > 0 for ex in example):
            return few_shot_with_examples(examples_it=(example,))
        else:
            raise ValueError("Empty sample document and/or empty sample answer")
    else:
        return zero_shot_prompt


def get_langchain_examples(examples_file_path: str) -> list[dict[str, str]]:
    return [
        {"input": _input, "output": _output}
        # Logic for building list placed inside list.
        for _input, _output in get_examples(examples_file_path)
    ]


def get_examples(examples_file_path: str) -> list[tuple[str, str]]:
    suffix = pathlib.Path(examples_file_path).suffix.lower()
    match suffix.strip():
        case ".tsv":
            return parse_tsv_file(examples_file_path)
        case ".txt" | "":
            return parse_input_output(examples_file_path)
        case _:
            raise ValueError(f"Presently unsupported examples file format {suffix}")


def parse_csv_file(file_path: str) -> list[tuple[str, str]]:
    with open(file_path, "r", encoding="utf-8") as file:
        # Set the delimiter to a tab character
        return parse_rows(csv.reader(file))

def parse_tsv_file(file_path: str) -> list[tuple[str, str]]:
    with open(file_path, "r", encoding="utf-8") as file:
        # Set the delimiter to a tab character
        return parse_rows(csv.reader(file, delimiter="\t"))


def parse_rows(reader) -> list[tuple[str, str]]:
    parsed = []
    for row in reader:
        if len(row) == 0:
            continue
        if row[0] == "query":
            continue
        if len(row) != 2:
            logger.warning(f"Row does not have 2 (query, response) columns: {row}")
            continue
        parsed.append((decode_whitespace(row[0]), decode_whitespace(row[1])))
    return parsed


def parse_input_output(examples_file_path: str) -> list[tuple[str, str]]:
    def parse_example(raw_example: str) -> tuple[str, str]:
        _input, _output = (
            elem.strip()
            for elem in re.split("input:|output:", raw_example)
            if len(elem.strip()) > 0
        )
        return _input, _output

    with open(examples_file_path, encoding="utf-8") as ef:
        raw_str = ef.read()
        return [
            parse_example(example.strip())
            for example in raw_str.split("\n\n")
            if len(example.split()) > 0
        ]


def get_document_level_example(sample_document_path: str, sample_answer_path: str) -> tuple[str, str]:
    with open(sample_document_path, encoding="utf-8") as sample_document:
        # not normalizing newlines since those might be useful
        query = sample_document.read()
    answer = ""
    with open(sample_answer_path, encoding="utf-8") as sample_answers:
        reader = csv.DictReader(sample_answers, delimiter="\t")
        for row in reader:
            answer += row["query"] + "\n"
    return query, answer


def zero_shot_prompt(system_prompt: str, query: str) -> Sequence[Message]:
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": query},
    ]
    return messages


def empty_prompt(system_prompt: str, query: str) -> Sequence[Message]:
    return []