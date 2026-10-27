<?xml version="1.0" encoding="UTF-8"?>
<!--
  Simplifies the critical edition of Li Seint Confessor (TEI with apparatus, witnesses, choice/orig/reg,
  abbreviations...) into plain edition TEI valid against ../dapytains-sc/schema/cllg-tei.rng.

  What is kept       : the edition text (lem, i.e. the base reading), refsDecl/citeStructure, div/head/p/l/lg,
                       lb/pb/cb, hi, seg, note, persName, listPerson, the witness list (as bibl).
  What is flattened  : choice(orig|reg) -> one layer ($layer), choice(abbr|expan) -> expansion (or abbreviation
                       in the 'orig' layer), pc/ex are unwrapped, app -> lem only.
  What is converted  : placeName/rs -> name[@type], said -> quote[@type='speech'][@ana=speaker],
                       corr[@type='add'] -> supplied, corr[@type='del'] -> dropped (the corrected reading is kept).
  What is dropped    : rdg (variant readings), msDesc, listPlace/settingDesc, variantEncoding, projectDesc,
                       birth/death in person.

  Parameter layer: 'reg' (default, regularised text) or 'orig' (diplomatic text).
  XSLT 3.0 (Saxon): python scripts/simplify.py, or saxon -s:file.xml -xsl:XSL/simplify-for-dapytains.xsl layer=reg
  (entities must already be expanded, see scripts/to_dapytains.py)
-->
<xsl:stylesheet version="3.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns="http://www.tei-c.org/ns/1.0"
  xmlns:t="http://www.tei-c.org/ns/1.0"
  exclude-result-prefixes="t">

  <xsl:output method="xml" encoding="UTF-8" indent="no"/>
  <xsl:param name="layer" select="'reg'"/>

  <xsl:mode on-no-match="shallow-copy"/>

  <xsl:template match="processing-instruction()"/>

  <!-- ============ header ============ -->
  <xsl:template match="t:sourceDesc">
    <sourceDesc>
      <xsl:apply-templates select="t:bibl|t:listWit/t:witness"/>
    </sourceDesc>
  </xsl:template>

  <xsl:template match="t:witness">
    <bibl>
      <xsl:copy-of select="@xml:id"/>
      <xsl:apply-templates select="node()"/>
    </bibl>
  </xsl:template>

  <xsl:template match="t:encodingDesc">
    <encodingDesc><xsl:apply-templates select="t:refsDecl"/></encodingDesc>
  </xsl:template>

  <xsl:template match="t:settingDesc"/>

  <xsl:template match="t:person">
    <person>
      <xsl:copy-of select="@xml:id|@corresp"/>
      <xsl:apply-templates select="t:persName|t:note"/>
    </person>
  </xsl:template>

  <xsl:template match="t:TEI/@type"/>
  <xsl:template match="t:teiHeader/@n"/>

  <!-- ============ apparatus and alternatives ============ -->
  <xsl:template match="t:app"><xsl:apply-templates select="t:lem/node()"/></xsl:template>

  <!-- choice: pick the diplomatic (orig, abbr, sic) or the regularised (reg, expan, corr) alternative -->
  <xsl:template match="t:choice">
    <xsl:variable name="pick" select="if ($layer = 'orig') then (t:orig|t:abbr|t:sic)[1] else (t:reg|t:expan|t:corr)[1]"/>
    <xsl:apply-templates select="($pick, .)[1]/node()"/>
  </xsl:template>

  <xsl:template match="t:pc|t:ex|t:surname|t:lem"><xsl:apply-templates select="node()"/></xsl:template>
  <xsl:template match="t:rdg"/>

  <xsl:template match="t:corr[@type='del']"/>
  <xsl:template match="t:corr[@type='add']">
    <supplied reason="omitted"><xsl:apply-templates select="node()"/></supplied>
  </xsl:template>
  <xsl:template match="t:corr"><xsl:apply-templates select="node()"/></xsl:template>

  <!-- ============ text ============ -->
  <xsl:template match="t:placeName|t:rs">
    <name>
      <xsl:attribute name="type">
        <xsl:choose><xsl:when test="self::t:placeName">place</xsl:when><xsl:otherwise>rs</xsl:otherwise></xsl:choose>
      </xsl:attribute>
      <xsl:copy-of select="@ref"/>
      <xsl:apply-templates select="node()"/>
    </name>
  </xsl:template>

  <xsl:template match="t:said">
    <quote type="speech">
      <xsl:if test="@who"><xsl:attribute name="ana" select="@who"/></xsl:if>
      <xsl:apply-templates select="node()"/>
    </quote>
  </xsl:template>

  <!-- @facs is a space-separated list of URIs -->
  <xsl:template match="@facs">
    <xsl:attribute name="facs" select="string-join(tokenize(., '[\s,]+')[.], ' ')"/>
  </xsl:template>

  <xsl:template match="t:seg/@lang|t:body/@lang">
    <xsl:attribute name="xml:lang" select="."/>
  </xsl:template>
</xsl:stylesheet>
