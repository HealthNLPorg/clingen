package org.healthnlp.clingen;

import org.apache.ctakes.typesystem.type.relation.AttributeRelation;

import java.util.function.Function;

/**
 * @author SPF , chip-nlp
 * @since {7/21/2026}
 */
public class ClinGenUtil {

   private ClinGenUtil() {}

   static final Function<AttributeRelation,String> getGene = r -> r.getArg1().getTextRepresentation();

   static final Function<AttributeRelation,String> getAttribute = r -> r.getArg2().getTextRepresentation();


}
