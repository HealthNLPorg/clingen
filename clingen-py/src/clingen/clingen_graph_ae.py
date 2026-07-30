import logging
import torch

from ctakes_pbj.component.cas_annotator import *

from clingen.clingen_constants import *
from clingen.clingen_graph import ClinGenGraph

logger = logging.getLogger(__name__)

class ClinGenGraphAE(CasAnnotator):

    def __init__(self):
        self.clingen_graph = None
        self.initial_state = None
        self.clingen_prompt_path = None
        self.write_output_queue = None
        self.hf_token = None
        self.use_cpu = False
        self.model_id = None
        self.max_new_tokens = None
        self.max_length = None
        self.examples_file = None
        self.sample_document = None
        self.sample_answer = None
        self.query_tsv = None
        self.anchor = None
        self.attributes = None
        self.can_run = False

    def declare_params(self, arg_parser):
        arg_parser.add_arg('--clingen_prompt_path', default=PROMPT_PATH_CLINGEN)
        arg_parser.add_arg('-wq', '--write_output_queue', default=QUEUE_WRITE_OUTPUT)
        arg_parser.add_arg('-hf', '--hf_token', type=str, default=HUGGINGFACE_TOKEN)
        arg_parser.add_arg('--use_cpu', type=str, default=USE_CPU)
        # Arguments from the prototype.
        arg_parser.add_arg('--model_id', default=MODEL_ID)
        arg_parser.add_arg("--max_new_tokens", type=int, default=MAX_NEW_TOKENS)
        arg_parser.add_arg("--max_length", type=int, default=MAX_LENGTH)
        arg_parser.add_arg("--prompt_file", type=str, default=None)
        arg_parser.add_arg("--examples_file", type=str, default=EXAMPLES_FILE)
        arg_parser.add_arg("--sample_document", type=str, default=None)
        arg_parser.add_arg("--sample_answer", type=str, default=None)
        arg_parser.add_arg("--query_tsv", type=str, default=None)
        arg_parser.add_arg("--anchor", type=str, default=None)
        arg_parser.add_arg("--attributes", nargs="+", default=None)

    def init_params(self, args):
        self.clingen_prompt_path = args.clingen_prompt_path
        self.write_output_queue = args.write_output_queue
        self.hf_token = args.hf_token
        self.use_cpu = args.use_cpu=='yes' or args.use_cpu=='true'
        self.model_id = args.model_id
        self.max_new_tokens = args.max_new_tokens
        self.max_length = args.max_length
        self.examples_file = args.examples_file
        self.sample_document = args.sample_document
        self.sample_answer = args.sample_answer
        self.query_tsv = args.query_tsv
        self.anchor = args.anchor
        self.attributes = args.attributes
        self.can_run = torch.cuda.is_available() or self.use_cpu

    def initialize(self):
        if not self.can_run:
            logger.info("ClinGen Graph will not run as there are no GPUs and --use-cpu is not set to yes.")
            return
        # logger.info(f"Current Directory: {os.getcwd()}")
        with open(self.clingen_prompt_path, 'r') as f:
            clingen_prompt = f.read()
        self.clingen_graph = ClinGenGraph()
        self.clingen_graph.create_graph(examples_file=self.examples_file,
                                        sample_document=self.sample_document,
                                        sample_answer=self.sample_answer,
                                        anchor=self.anchor,
                                        attributes=self.attributes,
                                        query_tsv=self.query_tsv,
                                        write_output_queue=self.write_output_queue,
                                        hf_token=self.hf_token,
                                        use_cpu=self.use_cpu,
                                        model_id=self.model_id,
                                        max_new_tokens=self.max_new_tokens,
                                        max_length=self.max_length
        )
        self.initial_state = {
            "clingen_prompt": clingen_prompt,
            "processing_complete": False
        }

    def process(self, cas):
        if not self.can_run:
            return None
        state = self.initial_state
        state["cas"] = cas
        cas = self.clingen_graph.run_graph(state)
        return cas

    def collection_process_complete(self):
        if self.can_run:
            self.send_stops()

    # Called when an exception is thrown.
    def handle_exception(self, thrower, exceptable, initializing=False):
        if self.can_run:
            self.clingen_graph.handle_exception()

    def send_stops(self):
        if self.can_run:
            self.clingen_graph.send_stops()
