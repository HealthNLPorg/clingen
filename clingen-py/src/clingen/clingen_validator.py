import json
import logging
from collections.abc import Collection, Mapping, Sequence

from clingen.clingen_constants import GENE, GENE_ATTRIBUTES

logger = logging.getLogger(__name__)


class Validator:
    def __init__(self, anchor: str = GENE, attributes = GENE_ATTRIBUTES) -> None:
        self.anchor = anchor
        self.attributes = attributes

    @staticmethod
    def parse_json(raw_output: str) -> Mapping[str, Sequence[str]] | None:
        try:
            return json.loads(raw_output)
        except Exception:
            return None

    @staticmethod
    def get_singleton_text(entry_name: str, entries_dict: Mapping[str, Sequence[str]]) -> str:
        entries = entries_dict.get(entry_name, [])
        if isinstance(entries, str):
            logger.warning(
                "entry list %s for item %s does not follow singleton list schema",
                entries,
                entry_name,
            )
            return entries
        for entry in entries:
            if entry and isinstance(entry, str) and entry.strip():
                return entry
            else:
                logger.warning("Malformed entry value %s for %s", entry, entry_name)
        return ""


    @staticmethod
    def get_anchor_attributes( raw_output: str,
                               anchor: str, attributes: Collection[str] ) -> Mapping[str, str] | None:
        if raw_output is None or len(raw_output) < 3:
            return None
        # output_dict is a Mapping[str, Sequence[str]]
        output_dict = Validator.parse_json(raw_output)
        if not output_dict:
            return None
        anchor_text = Validator.get_singleton_text(entry_name=anchor, entries_dict=output_dict)
        if not anchor_text:
            return None
        item_dict = {anchor: anchor_text}
        for attribute in attributes:
            item_dict[attribute] = Validator.get_singleton_text(entry_name=attribute, entries_dict=output_dict)
        return item_dict

