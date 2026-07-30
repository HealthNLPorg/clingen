from typing import Collection

from langgraph.graph import StateGraph, END

from pbj_langgraph.pbj_send_node import PBJSendNode

from clingen.clingen_constants import *
from clingen.clingen_state import ClinGenState
from clingen.clingen_llm_node import ClinGenLLMNode
from clingen.clingen_to_cas import ClinGenCasImporter

NODE_FIND_CLINGEN = 'find_clingen'
NODE_FILL_CAS = 'fill_cas'
NODE_WRITE_OUTPUT = 'write_output'
NODE_STORE_CAS = 'store_cas'

OPTION_FILL_CAS = 'fill_cas'
OPTION_WRITE_OUTPUT = 'write_output'
OPTION_END_GRAPH = 'end_graph'

# We have a choice after finding clingen NODE_FIND_CLINGEN.
# One edge goes through post-processing of clingen, the other skips to the end of the graph.
fill_cas_or_write = {
    OPTION_FILL_CAS: NODE_FILL_CAS,
    OPTION_WRITE_OUTPUT: NODE_WRITE_OUTPUT
}

def has_clingen(state: ClinGenState):
    sentences_io = state["sentences_io"]
    if not sentences_io:
        return OPTION_WRITE_OUTPUT
    return OPTION_FILL_CAS

class ClinGenGraph:
    def __init__(self):
        self.graph = None
        self.write_output_node = None
        self.final_cas = None

    def create_graph(self,
                     sample_document: str | None,
                     sample_answer: str | None,
                     anchor: str | None,
                     attributes: Collection[str] | None,
                     query_tsv: str | None,
                     examples_file: str = EXAMPLES_FILE,
                     write_output_queue: str = QUEUE_WRITE_OUTPUT,
                     hf_token: str = HUGGINGFACE_TOKEN,
                     use_cpu: bool = False,
                     model_id: str = MODEL_ID,
                     max_new_tokens: int = MAX_NEW_TOKENS,
                     max_length: int = MAX_LENGTH,
    ):
        """Create a graph that has finds in text:
            1. Gene - GENE
            2. Variant Syntax, Nucleotide Change - SYNTAX_N
            3. Variant Syntax, Protein Change - SYNTAX_P
            4. Variant Allele Frequency - VAF
            5. Variant Type - TYPE
            and calls for output.

         Args:
             :param query_tsv:
             :param attributes:
             :param anchor:
             :param sample_answer:
             :param sample_document:
             :param examples_file:
             :param write_output_queue: a queue to send the cas for writing output.
             :param hf_token: HuggingFace token for access to our trained model.
             :param use_cpu: If there is no GPU then this must be set to True or LGT will not find tlinks.
             :param model_id:
             :param max_new_tokens:
             :param max_length:
         """

        # Clean State -> Get Doc -> Ping Reader -> Find clingen -> Put clingen in Cas -> Write Output
        #                                        -> (or Skip clingen processing)      ->
        #                                                       ->  ( or Skip clingen Post-Processing )  ->
        graph = StateGraph(ClinGenState)
        # Extracts Clinical Genomics.
        find_clingen_node = ClinGenLLMNode(model_id=model_id,
                                           hf_token=hf_token,
                                           use_cpu=use_cpu,
                                           max_new_tokens=max_new_tokens,
                                           examples_file=examples_file,
                                           examples=None,
                                           sample_document=sample_document,
                                           sample_answer=sample_answer
                                           )
        # Puts clingen into cas.
        fill_cas_node = ClinGenCasImporter()
        # Sends the cas to an output writer.
        self.write_output_node = PBJSendNode(target_queue=write_output_queue)

        graph.add_node(NODE_FIND_CLINGEN, find_clingen_node)
        graph.add_node(NODE_FILL_CAS, fill_cas_node)
        graph.add_node(NODE_WRITE_OUTPUT, self.write_output_node)
        graph.add_node(NODE_STORE_CAS, self.store_cas_node)

        graph.set_entry_point(NODE_FIND_CLINGEN)
        graph.add_conditional_edges(NODE_FIND_CLINGEN, has_clingen, fill_cas_or_write)
        graph.add_edge(NODE_FILL_CAS, NODE_WRITE_OUTPUT)
        graph.add_edge(NODE_WRITE_OUTPUT, NODE_STORE_CAS)
        graph.add_edge(NODE_STORE_CAS, END)
        self.graph = graph.compile()

    def run_graph(self, state: ClinGenState):
        # Once the END is hit, the actual state of state and its members is inconsistent.
        # We MUST use an internal cas value to ensure that what we have after the graph executes is the
        # true final cas.
        # self.final_cas = state["cas"]
        self.graph.invoke(state, config={"recursion_limit": 1000})
        return self.final_cas

    def send_stops(self):
        self.write_output_node.send_stop()

    def handle_exception(self):
        self.write_output_node.handle_exception()

    def store_cas_node(self, state: ClinGenState):
        self.final_cas = state["cas"]
        return {}

