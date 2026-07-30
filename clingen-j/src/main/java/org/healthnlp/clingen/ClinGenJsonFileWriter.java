package org.healthnlp.clingen;

import org.apache.ctakes.core.cc.AbstractFileWriter;
import org.apache.ctakes.core.pipeline.PipeBitInfo;
import org.apache.ctakes.core.util.doc.SourceMetadataUtil;
import org.apache.ctakes.typesystem.type.refsem.Element;
import org.apache.ctakes.typesystem.type.relation.AttributeRelation;
import org.apache.ctakes.typesystem.type.structured.Corpus;
import org.apache.ctakes.typesystem.type.textsem.IdentifiedAnnotation;
import org.apache.uima.analysis_engine.AnalysisEngineProcessException;
import org.apache.uima.fit.util.JCasUtil;
import org.apache.uima.jcas.JCas;
import org.apache.uima.jcas.cas.FSArray;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;


import java.io.*;
import java.util.*;
import java.util.stream.Collectors;

import static org.apache.ctakes.core.pipeline.PipeBitInfo.TypeProduct.*;

/**
 * @author SPF , chip-nlp
 * @since {4/20/2026}
 */
@PipeBitInfo (
      name = "ClinGenJsonFileWriter",
      description = "Writes gene attribute relations in a json file.",
      role = PipeBitInfo.Role.WRITER,
      dependencies = { DOCUMENT_ID, IDENTIFIED_ANNOTATION, GENERIC_RELATION },
      usables = { DOCUMENT_ID_PREFIX }
)
public class ClinGenJsonFileWriter extends AbstractFileWriter<Collection<ClinGenJsonFileWriter.GeneLink>> {

   static private final Logger LOGGER = LoggerFactory.getLogger( "ClinGenJsonFileWriter" );


   static private final String CORPUS_NOT_SET = "Corpus not set";
   private String _corpusName = CORPUS_NOT_SET;
   private String _currentPid = "";
   // Collection of gene attribute Links for current patient.
   private final Collection<GeneLink> _geneLinks = new HashSet<>();
   private boolean _isFirstWrite = true;
   private boolean _isLastWrite = false;


   /**
    * Add medication data from the cas to table rows.
    * {@inheritDoc}
    */
   @Override
   public void process( final JCas jCas ) throws AnalysisEngineProcessException {
      if ( _corpusName.equals( CORPUS_NOT_SET ) ) {
         final Collection<Corpus> corpus = JCasUtil.select( jCas, Corpus.class );
         if ( corpus != null && !corpus.isEmpty() ) {
            _corpusName = corpus.stream()
                                .filter( Objects::nonNull )
                                .map( Corpus::getCorpusName )
                                .filter( Objects::nonNull )
                                .filter( c -> !c.isBlank() )
                                .findFirst()
                                .orElse( CORPUS_NOT_SET );
         }
      }
      final String pid = SourceMetadataUtil.getPatientIdentifier( jCas );
      if ( _currentPid.isBlank() ) {
         _currentPid = pid;
      }
      if ( !_currentPid.equals( pid ) ) {
         try {
            writeFile( getData(), "", "", "" );
         } catch ( IOException ioE ) {
            throw new AnalysisEngineProcessException( ioE );
         }
         _geneLinks.clear();
      }
      createData( jCas );
      _currentPid = pid;
   }

   /**
    * Write the json to file.
    * {@inheritDoc}
    */
   @Override
   public void collectionProcessComplete() throws AnalysisEngineProcessException {
      // The last patient doc med tlinks haven't been written yet.
      _isLastWrite = true;
      try {
         writeFile( getData(), "", "", "" );
      } catch ( IOException ioE ) {
         throw new AnalysisEngineProcessException( ioE );
      }
   }

   /**
    * Does nothing, not used.
    * @param jCas -
    */
   @Override
   protected void createData( final JCas jCas ) {
      final Collection<AttributeRelation> alinks = JCasUtil.select( jCas, AttributeRelation.class );
      final Collection<GeneLink> geneLinks = new HashSet<>();
      if ( alinks == null || alinks.isEmpty() ) {
         return;
      }
      for ( AttributeRelation alink : alinks ) {
         geneLinks.addAll( getGeneLinks( alink ) );
      }
      _geneLinks.addAll( geneLinks );
   }

   /**
    * {@inheritDoc}
    */
   @Override
   protected Collection<GeneLink> getData() {
      return _geneLinks;
   }

   /**
    * Does nothing, not used.
    * @param jsonObject -
    */
   @Override
   protected void writeComplete( final Collection<GeneLink> jsonObject ) {
   }

   /**
    * Returns the root output directory plus any subdirectory set using the "SubDirectory" parameter.
    * {@inheritDoc}
    */
   @Override
   protected String getOutputDirectory(JCas jcas, String rootPath, String documentId) {
      String subDirectory = getSimpleSubDirectory();
      if (subDirectory != null && !subDirectory.isEmpty()) {
         File outputDir = new File(rootPath + "/" + subDirectory);
         outputDir.mkdirs();
         return outputDir.getPath();
      } else {
         return rootPath;
      }
   }

   /**
    * {@inheritDoc}
    */
   @Override
   public void writeFile( final Collection<GeneLink> medTlinks,
                          final String outputDir,
                          final String documentId,
                          final String fileName ) throws IOException {
      final File file = new File( getOutputDirectory( null, getRootDirectory(), null ),
            _corpusName + "_clinGen.json" );
      LOGGER.info( "Writing Corpus Clinical Genomics Attributes to {} ...", file.getPath() );
      try ( Writer writer = new BufferedWriter( new FileWriter( file, !_isFirstWrite ) ) ) {
         if ( _isFirstWrite ) {
            writer.write( "{\n" );
            _isFirstWrite = false;
         }
         writer.write( "  \"" + _currentPid + "\": [\n" );
         final String array = medTlinks.stream()
                                       .sorted( Comparator.comparing( GeneLink::geneText )
                                                          .thenComparing( GeneLink::relation )
                                                          .thenComparing( GeneLink::labText ) )
                                       .map( GeneLink::toString )
                                       .collect( Collectors.joining(",\n" ) );
         if ( _isLastWrite ) {
            writer.write( array + "\n  ]\n}\n" );
         } else {
            // need a comma between patients.
            writer.write( array + "\n  ],\n" );
         }
      } catch ( IOException ioE ) {
         LOGGER.error( "Could not write json file {}", file.getPath() );
         LOGGER.error( ioE.getMessage() );
      }
   }



   /**
    *
    * @param element some Concept cTAKES element, e.g. Time or Date
    * @return annotations associated with the concept.
    */
   static private List<IdentifiedAnnotation> getMentions( final Element element ) {
      final FSArray<IdentifiedAnnotation> mentions =  element.getMentions();
      if ( mentions == null ) {
         return Collections.emptyList();
      }
      return mentions.stream()
                     .sorted( Comparator.comparing( IdentifiedAnnotation::getBegin )
                                        .thenComparing( IdentifiedAnnotation::getEnd ) )
                     .toList();
   }

   /**
    *
    * @param attributeRelation relation between gene and attribute.
    * @return GeneLink records containing covered text.
    */
   static private List<GeneLink> getGeneLinks( final AttributeRelation attributeRelation ) {
      final String relationType = attributeRelation.getCategory();
      final List<IdentifiedAnnotation> genes = getMentions( attributeRelation.getArg1() );
      final List<IdentifiedAnnotation> attributes = getMentions( attributeRelation.getArg2() );
      final List<GeneLink> geneLinks = new ArrayList<>();
      for ( IdentifiedAnnotation gene : genes ) {
         for ( IdentifiedAnnotation attribute : attributes ) {
            geneLinks.add(
                  new GeneLink( gene.getCoveredText(), relationType, attribute.getCoveredText() ) );
         }
      }
      return geneLinks;
   }

   /**
    * Record with hashcode and equals override so records with the same contents are equal.
    * @param geneText
    * @param relation
    * @param labText
    */
   public record GeneLink( String geneText, String relation, String labText ) {
      public String toString() {
         return "    [\"" + geneText + "\", \"" + relation + "\", \"" + labText + "\"]";
      }
      public int hashCode() {
         return toString().toUpperCase().hashCode();
      }
      public boolean equals( final Object other ) {
         return other instanceof GeneLink && toString().equalsIgnoreCase( other.toString() );
      }
   }


}