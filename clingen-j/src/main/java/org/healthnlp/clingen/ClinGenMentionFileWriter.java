package org.healthnlp.clingen;

import org.apache.ctakes.core.cc.AbstractTableFileWriter;
import org.apache.ctakes.core.pipeline.PipeBitInfo;
import org.apache.ctakes.typesystem.type.refsem.Element;
import org.apache.ctakes.typesystem.type.relation.AttributeRelation;
import org.apache.ctakes.typesystem.type.textsem.IdentifiedAnnotation;
import org.apache.uima.fit.util.JCasUtil;
import org.apache.uima.jcas.JCas;
import org.apache.uima.jcas.cas.FSArray;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.File;
import java.util.*;

import static org.apache.ctakes.core.pipeline.PipeBitInfo.TypeProduct.*;


/**
 * Todo - refactor and 'merge' parts of AbstractPatientFileWriter (maybe interface that one)?
 * @author SPF , chip-nlp
 * @since {3/20/2026}
 */
@PipeBitInfo (
      name = "ClinGenMentionFileWriter",
      description = "Writes clinical genomics relations in a table file.",
      role = PipeBitInfo.Role.WRITER,
      dependencies = { DOCUMENT_ID, IDENTIFIED_ANNOTATION, GENERIC_RELATION },
      usables = { DOCUMENT_ID_PREFIX }
)
public class ClinGenMentionFileWriter extends AbstractTableFileWriter {
   // If you do not need to utilize the entire cas, or need more than the doc cas, consider AbstractFileWriter<T>.
   static private final Logger LOGGER = LoggerFactory.getLogger( "ClinGenMentionFileWriter" );


   static private final List<String> HEADER
         = Arrays.asList( " Gene ", " Attribute Relation ", " Attribute Value ", " Snippet " );


   /**
    * {@inheritDoc}
    */
   @Override
   protected File getOutputFile( String outputDir, String documentId, String fileName) {
      return new File(outputDir, documentId + "_clinGenMentions." + getTableType().name().toLowerCase());
   }

   /**
    * {@inheritDoc}
    */
   @Override
   protected List<String> createHeaderRow( final JCas jCas ) {
      return HEADER;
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
    * @param jCas ye olde ...
    * @param gene annotation for gene.
    * @param attribute annotation for attribute.
    * @return the text between and including the two mentions.
    */
   static private String getSnippet( final JCas jCas, final IdentifiedAnnotation gene, final IdentifiedAnnotation attribute ) {
      final int begin = Math.min( gene.getBegin(), attribute.getBegin() );
      final int end = Math.max( gene.getEnd(), attribute.getEnd() );
      return jCas.getDocumentText().substring( begin, end );
   }

   /**
    *
    * @param jCas ye olde ...
    * @param attributeRelation relation between gene and attribute.
    * @return MentionText records containing covered text and covered snippets.
    */
   static private List<MentionText> getMentionTexts( final JCas jCas, final AttributeRelation attributeRelation ) {
      final String relationType = attributeRelation.getCategory();
      final List<IdentifiedAnnotation> genes = getMentions( attributeRelation.getArg1() );
      final List<IdentifiedAnnotation> attributes = getMentions( attributeRelation.getArg2() );
      final List<MentionText> mentionTexts = new ArrayList<>();
      for ( IdentifiedAnnotation gene : genes ) {
         for ( IdentifiedAnnotation attribute : attributes ) {
            mentionTexts.add(
                  new MentionText( gene.getCoveredText(), relationType, attribute.getCoveredText(), getSnippet( jCas, gene, attribute ) ) );
         }
      }
      return mentionTexts;
   }

   /**
    * {@inheritDoc}
    */
   @Override
   protected List<List<String>> createDataRows( final JCas jCas ) {
      final Collection<AttributeRelation> aRels = JCasUtil.select( jCas, AttributeRelation.class );
      if ( aRels == null || aRels.isEmpty() ) {
         return Collections.emptyList();
      }
      final List<AttributeRelation> alinks = aRels.stream()
                                                 .sorted( Comparator.comparing(ClinGenUtil.getGene)
                                                                    .thenComparing( AttributeRelation::getCategory ) )
                                                 .toList();
      final List<List<String>> rows = new ArrayList<>();
      for ( AttributeRelation alink : alinks ) {
         final List<MentionText> mentionTexts = getMentionTexts( jCas, alink );
         for ( MentionText mentionText : mentionTexts ) {
            rows.add( mentionText.getRow() );
         }
      }
      return rows;
   }

   private record MentionText( String gene, String relation, String attribute, String snippet ) {
      private List<String> getRow() {
         return Arrays.asList( gene, relation, attribute, snippet );
      }
   }


}