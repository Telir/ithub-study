<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
    <xsl:output method="html" encoding="UTF-8" indent="yes"/>

    <xsl:param name="teacher" select="'Борисов И.О.'"/>
    <xsl:param name="topic" select="'XML'"/>
    <xsl:param name="teacherTopic" select="'XSLT'"/>

    <xsl:key name="byTeacher" match="teacher" use="."/>
    <xsl:key name="byKeyword" match="keyword" use="."/>

    <xsl:template match="/">
        <html>
            <head>
                <title>Наши курсы</title>
            </head>
            <body>
                <h1>Наши курсы</h1>

                <h3>Курсы, которые читает <xsl:value-of select="$teacher"/></h3>
                <ul>
                    <xsl:for-each select="key('byTeacher', $teacher)/../..">
                        <li><xsl:value-of select="title"/></li>
                    </xsl:for-each>
                </ul>

                <h3>Курсы, которые используют <xsl:value-of select="$topic"/></h3>
                <ul>
                    <xsl:for-each select="key('byKeyword', $topic)/../..">
                        <li><xsl:value-of select="title"/></li>
                    </xsl:for-each>
                </ul>

                <h3>Курсы, которые читает <xsl:value-of select="$teacher"/> и в которых есть тема <xsl:value-of select="$teacherTopic"/></h3>
                <ul>
                    <xsl:for-each select="key('byTeacher', $teacher)[../../keywords/keyword = $teacherTopic]/../..">
                        <li><xsl:value-of select="title"/></li>
                    </xsl:for-each>
                </ul>
            </body>
        </html>
    </xsl:template>
</xsl:stylesheet>
