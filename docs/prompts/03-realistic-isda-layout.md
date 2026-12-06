# Synthetic ISDA Schedule and CSA layout specification

Render original synthetic Schedule and Paragraph 13 Credit Support Annex documents.
Do not extract, copy, reproduce, or embed text or pages from any Master Agreement
reference DOCX or PDF. The Master Agreement is incorporated by reference only.
Preserve the existing Pydantic schema, PostgreSQL ground-truth mapping, and Alfresco
upload pipeline.

1. Start page 1 with a centered masthead in Times New Roman: 11pt bold `SCHEDULE`,
   10pt regular `to the`, 11pt bold `2002 ISDA Master Agreement`, 10pt bold execution
   date and `between`, then both synthetic uppercase party names with their Party A
   and Party B labels. Follow with a concise incorporation-by-reference clause.
2. Use 10pt Times New Roman, 1-inch margins, and justified body text. Lay out
   lettered clauses in two columns with a 0.45-inch label column and a 6.05-inch
   text column across Parts 1-5 and Paragraph 13.
3. Use crisp 0.5pt bordered tables with `#F3F4F6` shaded headers for Part 3 document
   delivery, Paragraph 13(b)(ii) eligible collateral, and Paragraph 13(b)(iv)
   thresholds, MTAs, independent amounts, and rounding.
4. Include formal two-column execution signature blocks and Exhibit A Novation when
   applicable. Keep all agreement language original and synthetic.
5. Add a faint diagonal, non-text `#E5E7EB` `SYNTHETIC TEST AGREEMENT` watermark to
   every PDF page and a 7.5pt gray synthetic footer to both PDF and DOCX. Preserve
   image-only scanned PDF simulation where selected.

Registered-office and notice details are fictional fixture data. LEIs and all
contractual elections are synthetic. Runtime extraction prompts belong in
`src/viruvi_isda/prompts/`, not this engineering specification directory.
