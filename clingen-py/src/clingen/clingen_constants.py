QUEUE_DOC_INPUT = 'docInputQ'
QUEUE_PING_READY = 'pingReadyQ'
QUEUE_WRITE_OUTPUT = 'writeOutputQ'

MAX_NEW_TOKENS = 512
MAX_LENGTH = 8_000
BATCH_SIZE = 8

# Llama 3.1, instruction-tuned only optimized for multilingual dialogue.
# MODEL_ID = 'unsloth/Meta-Llama-3.1-8B-Instruct-bnb-4bit'
MODEL_ID = 'unsloth/Llama-3.1-8B-Instruct'

# MODEL_SEED = 62
HUGGINGFACE_TOKEN = ''

PROMPT_PATH_CLINGEN = 'resources/prompt/findClinGen.txt'
EXAMPLES_FILE = 'resources/examples/fake_examples.tsv'

USE_CPU = 'no'

# The anchor of any gene mention, the mention does not exist without a gene
GENE = "GENE"
# DNA Level; Nucleotide Change.  e.g. Single Nucliotide Variant SNV
ATTRIBUTE_NUCLEOTIDE = "SYNTAX_N"
# Protein Level; Amino Acid Change.  e.g. deletion
ATTRIBUTE_PROTEIN = "SYNTAX_P"
# Variant Allele Fraction (or Frequency) VAF
ATTRIBUTE_VAF = "VAF"
# Variant type (pathogenic, benign, unknown, etc.) and whether is parsed from source sentence (true if parsed from sentence, false if from section header)
ATTRIBUTE_TYPE = "TYPE"
GENE_ATTRIBUTES = {ATTRIBUTE_NUCLEOTIDE, ATTRIBUTE_PROTEIN, ATTRIBUTE_VAF, ATTRIBUTE_TYPE}

GENE_RELATIONS = {ATTRIBUTE_NUCLEOTIDE: "hasNucleotideChange",
                  ATTRIBUTE_PROTEIN: "hasProteinChange",
                  ATTRIBUTE_VAF: "hasVariantAlleleFraction",
                  ATTRIBUTE_TYPE: "hasVariationType"}
# Whether the variant is heterozygous (VAF > 50%)
HETEROZYGOUS_RELATION = "isHeterozygous"
UNKNOWN_RELATION = "Unknown_relation"
