# Conference Sheet seed

Use `apls-conference-seed.xlsx` to create the yearly Google Sheet. The CSVs are plain-text copies of the seed content.

1. Create a blank Google Sheet named **AP-LS Conference**.
2. Import the workbook with **File → Import → Upload → Replace spreadsheet**; remove the default `Sheet1` tab if present.
3. Preserve the exact tabs: `info`, `registration-rates`, `workshop-rates`, `workshops`.
4. Set general link access to Viewer and give co-chairs edit access directly.
5. Copy the ID from the Sheet URL into `SHEET_ID` in `conferences/_update-conference.R`.
6. From the project root, run `source("conferences/_update-conference.R")`. Compare `conferences/data/` with the seeds; resolve unexpected changes before continuing.

Co-chairs update the Sheet; the maintainer reruns the script and renders the site. Add one row per workshop to `workshops` as details are confirmed. Keep the seed workbook for future annual setup.

## Verify workshops against a source PDF

For a workshop PDF with the same numbered contents and detail headings as the 2027 descriptions, run the source check from the repository root. It uses Python 3 and `pdftotext` from Poppler. Use the date from the conference schedule. For 2027, the PDF supplies the times and CE hours, and `conferences/preconference/index.qmd` supplies the March 17 date.

1. Prepare the spreadsheet rows.

   ```sh
   python3 conferences/_check-workshop-source.py "$pdf" --date 2027-03-17 --prepare > workshop-rows.tsv
   ```

   Compare the rows with the PDF before pasting. Check presenter spelling and credentials, page continuations, and the last objective for each workshop. The 2027 PDF has two full-day, two morning half-day, and two afternoon half-day workshops on pages 2–7. Copy from a plain-text editor and paste in the `workshops` tab below the existing headers. Keep one row per workshop. Use semicolons between presenters, categories, and objectives. Within an objective, type `\;` for a literal semicolon.

2. Download the saved `workshops` tab as CSV. Compare every field with the PDF and sync the verified export. The comparison reports the sheet row and field for any difference. If it fails, check the original PDF and resolve the difference before syncing.

   ```sh
   python3 conferences/_check-workshop-source.py "$pdf" --date 2027-03-17 --check "$workshops_csv" &&
     Rscript conferences/_update-conference.R --workshops-csv "$workshops_csv"
   ```

3. Preview the [workshop listing](../preconference/index.qmd) and open every card. Check that titles, presenters, times, CE hours, descriptions, and the number of objectives match the source. If a future PDF uses a different layout, compare its fields directly or update the source check for that format.
