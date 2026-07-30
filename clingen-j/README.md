Java module for clingen project,
A LangGraph-based pipeline for extracting clinical genomics information from clinical/patient notes using few-shot prompting on LLMs.
Contains Java files to write output files.


[//]: # ()
[//]: # (**ClinGenJsonFileWriter**  )

[//]: # (Writes a file named after the corpus, with the suffix _clinGen.json.  )

[//]: # (The file contains genes and attributes written per-patient.  )

[//]: # (Accepts standard [Apache cTAKES]&#40;https://github.com/apache/ctakes&#41; FileWriter parameters:  )

[//]: # ()
[//]: # (|Parameter|Description|Class| Required | Default |)

[//]: # (|---|---|:---:|:--------:|---------|)

[//]: # (|OutputDirectory|Directory for all output files.|File|   Yes    |         |)

[//]: # (|SubDirectory|SubDirectory for files.|String|    No    |         |)

[//]: # ()
[//]: # ()
[//]: # (**ClinGenMentionFileWriter**  )

[//]: # (Writes a file named after the document, with the suffix _clinGenMentions.  )

[//]: # (Accepts standard [Apache cTAKES]&#40;https://github.com/apache/ctakes&#41; TableFileWriter parameters:  )

[//]: # ()
[//]: # (|Parameter|Description|Class|Required| Default |)

[//]: # (|---|---|:---:|:---:|---------|)

[//]: # (|OutputDirectory|Directory for all output files.|File|Yes|         |)

[//]: # (|SubDirectory|SubDirectory for files.|String|No|         |)

[//]: # (|TableType|Type of Table to write to File. Possible values are: BSV, CSV, HTML, TAB|String|No| bsv     |)


[//]: # ()
[//]: # (**ClinGenSections**  )

[//]: # (Contains regular expressions used to identify section types in clinical/patient notes.  )
