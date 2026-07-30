import logging
import re as regex

from more_itertools import one

from cassis import Cas

from ctakes_pbj.type_system.ctakes_types import (SignSymptom, SignSymptomMention,
                                                 Attribute, LabMention,
                                                 AttributeRelation)
from pbj_llm_tools.cas_concept_creator import CasConceptCreator
from pbj_llm_tools.cas_mention_creator import CasMentionCreator
from pbj_llm_tools.char_util import unicode_to_ascii

from clingen.clingen_constants import (GENE, GENE_ATTRIBUTES, GENE_RELATIONS, UNKNOWN_RELATION,
                                       HETEROZYGOUS_RELATION, ATTRIBUTE_VAF)
from clingen.clingen_state import ClinGenState
from clingen.clingen_validator import Validator


logger = logging.getLogger(__name__)


class ClinGenCasImporter:
    """
    Can move data from the model's output data to the Cas.
    Uses the currently favored paradigm (a la DeepPhe) of the Concept being the first-class citizen and holding
    references to text Mentions.
    Subclasses of the cTAKES type Element are used to represent Concepts.
    Subclasses of IdentifiedAnnotation are used for text Mentions.
    Likewise, Concept Relations are of primary import, while Mention Relations are secondary.
    Concept Relations use subclasses of the Relation type, Mention relations use subclasses of BinaryTextRelation.
    For various reasons, LLMs are terrible at returning text offsets, so we attempt
    to match the text of returned data with offsets in the document using some 3rd party code:
    https://shanechang.com/p/
    demystifying-text-anchoring-langextract/#building-your-own-a-dependency-free-text-alignment-algorithm
    """

    def __init__(self, threshold: float = 0.85):
        self.type_gene = None
        self.type_gene_mention = None
        self.type_lab = None
        self.type_lab_mention = None
        self.type_lab_relation = None
        self.cas_mention_creator = CasMentionCreator(threshold=threshold)
        self.cas_concept_creator = CasConceptCreator()

    def __call__(self, state: ClinGenState):
        self.add_genes_to_cas(state)

    def init_types(self, cas: Cas):
        """The best way to initialize types used by this class is with a Cas. Only done once."""
        if self.type_gene is not None:
            return
        self.type_gene = cas.typesystem.get_type(SignSymptom)
        self.type_gene_mention = cas.typesystem.get_type(SignSymptomMention)
        self.type_lab = cas.typesystem.get_type(Attribute)
        self.type_lab_mention = cas.typesystem.get_type(LabMention)
        self.type_lab_relation = cas.typesystem.get_type(AttributeRelation)

    def add_genes_to_cas(self, state: ClinGenState):
        """Entry point for adding tlink information found by LLM to the Cas."""
        sentences_io = state["sentences_io"]
        if not sentences_io:
            return
        cas = state["cas"]
        self.init_types(cas)
        # Create dicts of gene text to mention list, attribute text to mention list.
        all_gene_mentions = {}
        all_attr_mentions = {}
        # Dict{gene,Dict{attribute_name:List[attr_text]}]
        all_gene_attributes = {}
        for sentence_io in sentences_io:
            gene_dict = Validator.get_anchor_attributes(raw_output=sentence_io[2],
                                                        anchor=GENE, attributes=GENE_ATTRIBUTES)
            if not gene_dict:
                continue
            gene = gene_dict[GENE]
            if not gene:
                continue
            gene_mentions = self.cas_mention_creator.create_fragment_mentions(cas,
                                                                             self.type_gene_mention,
                                                                             fragment_text=sentence_io[1],
                                                                             fragment_begin=sentence_io[0],
                                                                             text=gene)
            all_gene_mentions.setdefault(gene, []).extend(gene_mentions)
            for attr_name in GENE_ATTRIBUTES:
                attribute = gene_dict[attr_name]
                if not attribute:
                    continue
                attr_mentions = self.cas_mention_creator.create_fragment_mentions(cas,
                                                                             self.type_lab_mention,
                                                                             fragment_text=sentence_io[1],
                                                                             fragment_begin=sentence_io[0],
                                                                             text=attribute)
                all_attr_mentions.setdefault(attribute, []).extend(attr_mentions)
                all_gene_attributes.setdefault(gene, {}).setdefault(attr_name, set()).add(attribute)

        all_attr_concepts = {}
        for attribute, attr_mentions in all_attr_mentions.items():
            all_attr_concepts[attribute] = self.cas_concept_creator.create_concept(cas, self.type_lab,
                                                                                   attribute, attr_mentions)
        for gene, gene_mentions in all_gene_mentions.items():
            gene_concept = self.cas_concept_creator.create_concept(cas, self.type_gene,
                                                                              gene, gene_mentions)
            gene_attributes = all_gene_attributes.setdefault(gene, {})
            if not gene_attributes:
                continue
            for attr_name, attributes in gene_attributes.items():
                logger.info(f"attr_name {attr_name} attributes {attributes} {type(attributes).__name__}")
                for attribute in attributes:
                    if not attribute:
                        continue
                    attr_concept = all_attr_concepts.get(attribute)
                    if not attr_concept:
                        logger.warning(f"No attribute concept for {attr_name} {attribute}")
                        continue
                    relation = self.type_lab_relation()
                    relation.category = GENE_RELATIONS.get(attr_name, UNKNOWN_RELATION)
                    relation.arg1 = gene_concept
                    relation.arg2 = attr_concept
                    cas.add(relation)
                    if attr_name == ATTRIBUTE_VAF and ClinGenCasImporter.is_heterozygous(attribute):
                        # Store additional relation if the variant is heterozygous (VAF > 50%)
                        heterozygous = self.type_lab_relation()
                        heterozygous.category = HETEROZYGOUS_RELATION
                        heterozygous.arg1 = gene_concept
                        heterozygous.arg2 = attr_concept
                        cas.add(heterozygous)


    @staticmethod
    def is_heterozygous(
            vaf: str | None, fraction_threshold: int = 50, fraction_pattern: str = r"([0-9]{1,2}(\.[0-9]+)?%)"
    ) -> bool | None:
        if vaf is None:
            return None
        if unicode_to_ascii(vaf.strip()).lower() == "heterozygous":
            return True
        def get_text(re_match: regex.Match) -> str:
            first, second = re_match.span()
            return vaf[first:second]
        match_texts = [
            get_text(re_match)
            for re_match in regex.finditer(pattern=fraction_pattern, string=regex.escape(vaf))
        ]
        try:
            vaf_percentage = one(
                match_texts,
                too_short=ValueError,
                too_long=IndexError,
            )
            return float(vaf_percentage.rstrip("%")) > fraction_threshold
        except ValueError:
            logger.warning(
                "No percentage formatted strings found in VAF finding: %s", vaf
            )
            return None
        except IndexError:
            logger.warning(
                "More than one percentage formatted strings found in VAF finding, returning maximum: %s",
                vaf,
            )

            return max(map(lambda m: float(m.rstrip("%")), match_texts)) > fraction_threshold
