# Clinical Genomics Gene and Gene Attribute Extractor.
**Clinical Genomics (ClinGen)**.

A [LangGraph](https://www.langchain.com/langgraph) and [Apache cTAKES-PBJ](https://github.com/apache/ctakes) 
-based pipeline for extracting clinical genomics information from clinical/patient notes using few-shot prompting on LLMs.  
Specifically, Genes and their Attributes.

## Overview

This project implements a multi-stage workflow that extracts Clinical Genomic triplets (genes, attributes, relations) from text using an LLM.
The default LLM used is [Llama-3.1-8B-Instruct](https://huggingface.co/unsloth/Meta-Llama-3.1-8B-Instruct),
but the model used can be changed by editing a python file and rebuilding 
or by editing an Apache cTAKES [piper file](https://github.com/apache/ctakes/wiki/Piper-Files), 
which does not require rebuilding code.

## Prerequisites

- A system with a [CUDA-enabled GPU](https://developer.nvidia.com/cuda/gpus) with at least 24GB VRAM
- A fresh virtual environment with Python 3.12
- Java 17
- [Apache Maven](https://maven.apache.org/) 3.x
- [Apache Artemis](https://artemis.apache.org/components/artemis/)
- [HuggingFace Account](https://huggingface.co/welcome)

A GPU with more than 24GB RAM is required to obtain the best results, running with full 16-bit floating point accuracy.
Smaller GPUs with less memory can still be used with LLMs that are smaller than the default.

### Installing Apache Maven
1. [Install Apache Maven](https://maven.apache.org/install.html)

### Installing Apache Artemis
1. [Install Apache Artemis](https://artemis.apache.org/components/artemis/documentation/latest/using-server.html#installation)
2. [Create a Broker](https://artemis.apache.org/components/artemis/documentation/latest/using-server.html#creating-a-broker-instance)


## Project Structure

### Source Code Structure
```
clingen source root/
├── build_CPU_ClinGen.sh               # Script to build ClinGen for systems without a GPU. 
├── build_GPU_ClinGen.sh               # Script to build ClinGen for systems with a GPU (recommended). 
├── build_only_ClinGen.sh              # Script to rebuild ClinGen if the source code has been modified. 
├── LICENSE                            # Legal License for use of ClinGen.
├── pom.xml                            # Definition of project for Apache Maven.
└── README.md                          # This file, general project information.
   clingen-bin/                        # Sub-Project to build the final binary installation. 
      target/                          # Does not exist until you run a build script.
         clingen-1.0.0-bin/            # The Runnable Binary.  Created by the build script.
   clingen-j/                          # Sub-Project with Java code used for Section recognition and Output. 
   clingen-py/                         # Sub-Project with Python code used for Gene and Attribute extraction. 
   pbj-langgraph-py/                   # Sub-Project extending cTAKES-PBJ for use with LangGraph. 
   pbj-llm-tools-py/                   # Sub-Project extending cTAKES-PBJ for use with LLMs. 
   pip-torch-cuda/                     # Sub-Project used to add 3rd-party components for LLMs.
```

### Runnable Binary Structure
```
clingen-1.0.0-bin/
├── README.md                          # This file, general project information.
└── LICENSE                            # Legal License for use of ClinGen.
   bin/                                # 
   └── runClinGen.sh                   # Script to run ClinGen on Linux (recommended).
   └── runClinGen_CPU.sh               # Script to run ClinGen on Linux without a GPU.
   config/                             # Library files and configution required for logging.
   lib/                                # Library files required to run ClinGen.
   python/                             # Intermediate python modules created to run ClinGen.
   resources/                          # 
      org/apache/ctakes/               # Resources from Apache cTAKES.
         core/sections/                # 
         └── ClinGenSections.bsv       # Section Headers and regular expressions used by ClinGen. 
      examples/                        #
      └── fake_examples.tsv            # Example sentences and discoveries that can be used to train ClinGen.      
      pipeline/                        # Pipeline definition files required to run ClinGen.
      └── ClinGen.piper                # Entry pipeline definition script. 
      prompt/                          # 
      └── findClinGen.txt              # LLM Prompt required to run ClinGen. 
```

## Building

After [installing Apache Maven](#Installing-Apache-Maven) and [installing Apache Artemis](#Installing-Apache-Artemis),
you must build the project [source code](#Source-Code-Structure) into a [runnable binary](#Runnable-Binary-Structure).  
The best way to do this is with one of the build scripts provided with the source files.  
If you have a system with a GPU, use the `build_GPU_ClinGen.sh` script. Otherwise, use the `build_CPU_ClinGen.sh` script.
It is **highly recommended** that you use a system with a GPU. CPU-only systems may be very slow in processing or may not work at all.
If you are using CUDA version 12.6 or 12.8, when you run the `build_GPU_ClinGen.sh` script, add the command line parameter `-Dcuda.version=<version>`,
where `<version>` is *126* or *128*.  For instance:
```bash
./build_GPU_ClinGen.sh -Dcuda.version=128
```
You do not need to use this parameter for CUDA 13.0.
To find your CUDA version or compatibility, you can run one of the following commands:
```bash
nvcc -V
```
```bash
nvidia-smi
```

After running the build script there will be a new directory in `clingen source root/clingen-bin/target/` named `clingen-1.0.0-bin/`.
This is the [runnable binary](#Runnable-Binary-Structure).  
You can run the project within this directory, but it is recommended that you move the `clingen-1.0.0-bin/` directory to another location.
The behavior of the runnable binary can be customized by modifying the [piper files](https://github.com/apache/ctakes/wiki/Piper-Files) in the `resources/pipeline/` directory,
and moving the binary to another location can help prevent accidental loss of customizations upon rebuilding.

The first time you run ClinGen, it will fetch and install the [Llama-3.1-8B-Instruct](https://huggingface.co/unsloth/Meta-Llama-3.1-8B-Instruct) LLM from [HuggingFace](https://huggingface.co/).  
Before you run the first time, you may need to register and obtain a [HuggingFace token](https://huggingface.co/docs/hub/en/security-tokens) for its use.  

## Running

Within the `clingen-1.0.0-bin/` directory there is a `bin/` directory containing a script named `runClinGen.sh`.
To use the `runClinGen.sh` script you must specify values for the following Command-Line Parameters:
```
InputDirectory (-i)      # The directory containing clinical notes.
OutputDirectory (-o)     # The directory to which output files should be written.
ArtemisBroker (-a)       # The directory to an Apache Artemis broker. 
(++hf_token)             # A token for your HuggingFace account.  Only required for non-default models.
```
> [!NOTE]
> `path/to/myBroker` should point to the directory you created when [Installing Apache Artemis](#Installing-Apache-Artemis)

> [!NOTE]
> The parameter ++hf_token, if required, must be the last parameter on the command-line.

Run the complete pipeline:
```bash
./bin/runClinGen.sh -i path/to/myDocs -o path/to/myOutput -a /path/to/my_broker ++hf_token abc123
```

This script runs a multi-stage workflow that:

1. Starts an [Apache Artemis](https://artemis.apache.org/components/artemis/) Broker.
2. Runs an [Apache cTAKES](https://github.com/apache/ctakes) document file reader.
3. Extracts clinical genomic triplets (genes, attributes, relations) from text using an LLM.
4. Aggregates note-level data into patient-level information and writes output.
5. Shuts down the [Apache Artemis](https://artemis.apache.org/components/artemis/) broker.

Steps 2 through 4 are run in a loop over the entire document corpus using an [Apache Artemis](https://github.com/apache/artemis) Broker to handle communication between processes in queues.


### Input Data Format

The pipeline expects directories containing text files as input:
```
corpus/                                # Corpus directory.  Point to this directory when running.
   patient_A/                          # Patient directory.
   ├── Document_1.txt                  # Plaintext file containing clinical note.
   ├── Document_2.txt                  # Plaintext file containing clinical note.
   └── Document_3.txt                  # Plaintext file containing clinical note.
   patient_B/                          # Patient directory.
   ├── Document_1.txt                  # Plaintext file containing clinical note.
   ├── Document_2.txt                  # Plaintext file containing clinical note.
   └── Document_3.txt                  # Plaintext file containing clinical note.
```


### Output Data Format

The pipeline creates a directory containing log files, and subdirectories with output files:
```
output root/                           # Output directory.  Point to this directory when running.
├── ctakes_artemis_start.log           # Log file from Apache Artemis.
├── ctakes_artemis_stop.log            # Log file from Apache Artemis.  Normally empty.
├── ctakes_ClinGen_output.log          # Log file from the Output Writer.
└── clingen_py.log                     # Log file from the main Gene and Attribute Extractor.
   json/                               #                               
   └── Corpus_clinGen.json             # JSON file containing genes and attributes for all patients in the corpus.
   mention/                            #
       patient_A/                      # Patient output directory.
       ├── Doc1_clinGenMentions.html   # Table containing gene and attribute information for Doc1.
       ├── Doc2_clinGenMentions.html   # Table containing gene and attribute information for Doc2.
       └── Doc3_clinGenMentions.html   # Table containing gene and attribute information for Doc3.
       patient_B/                      # Patient output directory.
       ├── Doc1_clinGenMentions.html   # Table containing gene and attribute information for Doc1.
       ├── Doc2_clinGenMentions.html   # Table containing gene and attribute information for Doc2.
       └── Doc3_clinGenMentions.html   # Table containing gene and attribute information for Doc3.
```

#### JSON Output File Format

```json
{
  "patient_A": [
    ["BRCA1", "hasNucleotideChange", "c.2706A>C"],
    ["BRCA1", "hasVariantAlleleFraction", "heterozygous"],
    ["BRCA1", "isHeterozygous", "heterozygous"]
  ],
  "patient_B": [
    ["ERCC6L2", "hasNucleotideChange", "c.2189del"],
    ["ERCC6L2", "hasProteinChange", ".(Gly730Aspfs*50"],
    ["ERCC6L2", "hasVariantAlleleFraction", "heterozygous"],
    ["ERCC6L2", "hasVariationType", "pathogenic"],
    ["ERCC6L2", "isHeterozygous", "heterozygous"]
  ]
}
```
In the json, there is an entry for each patient consisting of the patient ID and a list of the patient's genes,
their relations to attributes, and the gene attributes.

**Gene**
Gene names are taken directly from the text and not normalized. 
A single real-world gene mentioned more than once in documents may be repeated in the output.

**Attribute Relation**  
The type of relation between a Gene and Attribute. There are 5 types of relations extracted by ClinGen: 
- hasNucleotideChange : 
- hasProteinChange : 
- hasVariantAlleleFraction : 
- hasVariationType :
- isHeterozygous :

**Attribute Value**
Attribute values are taken directly from the text and not normalized.
A single real-world attribute value mentioned more than once in documents may be repeated in the output.


The Mention Table Files are secondary outputs containing multiple possibilities of genes and attributes. 
They are not the primary and more usable output from ClinGen. 
Refer to them only when the json output may contain misinformation. 

#### HTML Table Output File Format

<!DOCTYPE html>
<html>
<head>
<style>
table {
  margin-left: auto;
  margin-right: auto;
}
</style>
</head>
<body>

<table>
 <thead>
  <tr>
    <th> Gene </th>
    <th> Attribute Relation </th>
    <th> Attribute Value </th>
    <th> Snippet </th>
  </tr>
 </thead>
  <tr>
    <td>BRCA1</td>
    <td>hasNucleotideChange</td>
    <td>c.2706A>C</td>
    <td>BRCA1 c.2706A>C</td>
  </tr>
  <tr>
    <td>BRCA1</td>
    <td>hasVariantAlleleFraction</td>
    <td>heterozygous</td>
    <td>heterozygous for a variant of uncertain significance BRCA1</td>
  </tr>
 <tfoot>
  <tf>
  </tf>
 <tfoot>
</table>
</body>
</html>

**Gene**
Gene names are taken directly from the text and not normalized.
A single real-world gene mentioned more than once in documents may be repeated in the output.

**Attribute Relation**  
The type of relation between a Gene and Attribute. There are 5 types of relations extracted by ClinGen:
- hasNucleotideChange :
- hasProteinChange :
- hasVariantAlleleFraction :
- hasVariationType :
- isHeterozygous :

**Attribute Value**
Attribute values are taken directly from the text and not normalized.
A single real-world attribute value mentioned more than once in documents may be repeated in the output.

**Snippet**
Portion of document text between the mention of the gene and the attribute value.

##### Customizing the Table File Type

You can set the table file type to be one of the following:
- BSV : Bar-Separated Value
- CSV : Comma-Separated Value
- TAB : Tab-separated Value
- HTML:  HyperText Markup Language.

*BSV* files are the easiest to import into some other tools, such as NLP applications. They can also be imported into spreadsheet applications.    
*CSV* files are the easiest to automatically import into spreadsheet applications.  
*TAB* files can be slightly more readable than others. They can also be imported into spreadsheet applications.  
*HTML* files are very readable in a web browser.  This is the default table file type for ClinGen.

To change the format of the output table files, change the value of the parameter `TableType` in the `ClinGen_Output.piper` file in the `resources/pipeline/` directory.
```
// You can change the file type for output tables to one of the following: BSV, CSV, TAB, or HTML.
set TableType=HTML
add ClinGenMentionFileWriter
```


### Empty output files

If the output files are empty, check the file `clingen_py.log` for the following line:
```
ClinGen will not run as there are no GPUs and --use-cpu is not set to yes.
```
If you see this line then the system could not find a CUDA-enabled GPU.
If you have a CUDA-enabled GPU then make certain that [NVIDIA drivers](https://www.nvidia.com/en-us/drivers/) for the gpu are installed.  
If you do not have a GPU, make sure you are running the script `runClinGen_CPU.sh` and not `runClinGen.sh`.


## Acknowledgments

This software was created as part of the **[Cancer Deep Phenotyping (DeepPhe)](https://deepphe.github.io/)** project,
supported by the [National Cancer Institute's Information Technology for Cancer Research (ITCR) initiative](https://www.cancer.gov/about-nci/organization/cssi/research/itcr)
(Grant #U24CA248010).

This module uses **[HNLP-TimeNorm](https://github.com/HealthNLPorg/hnlp-timenorm)** for time expression normalization.  
The implementation is a Java adaptation of the [original Scala version](https://github.com/clulab/timenorm) developed by the
Computational Language Understanding (CLU) Lab at the University of Arizona.



Notes:

If building ClinGen fails with an error regarding libxml2, run the following:
```commandline
sudo apt update
sudo apt install libxml2-dev libxslt1-dev zlib1g-dev python3-dev
```

On MacOS:
```commandline
brew install libxml2 libxslt
```

On Red Hat:
```commandline
sudo dnf install libxml2-devel libxslt-devel python3-devel
```

On Conda:
```commandline
conda install lxml=4.9.4
```

