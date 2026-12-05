fix(export): keep zero-tax lines in the invoice total

Lines with a zero tax rate were dropped by a filter before the total was computed, so an invoice with one such line came out short by that line's net amount. The filter was there to skip empty rows, but it tested the tax field instead of the amount.

The filter now checks the amount. A line with a zero rate gets a tax of 0 and is added to the total like any other line.

Added a test with a three-line invoice where the middle line has a zero rate.

Closes #412
