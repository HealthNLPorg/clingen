from typing import List, Tuple

from pbj_langgraph.cas_state import CASState

class ClinGenState(CASState):
    # Never clear this.
    clingen_prompt: str

    # Tuple is sentence offset, sentence text, model output for sentence.
    # sentences_io: List[Tuple[int, str,Sequence[str]]]
    sentences_io: List[Tuple[int, str, str]]
