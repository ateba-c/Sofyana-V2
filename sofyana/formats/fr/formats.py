# French dates and month/day names, but numbers rendered by templates keep a dot:
# they end up in SVG coordinates, CSS widths and data attributes, where "140,0" breaks
# the drawing. Numbers shown to children are formatted by the generators as text.
DECIMAL_SEPARATOR = '.'
THOUSAND_SEPARATOR = ''
NUMBER_GROUPING = 0
USE_THOUSAND_SEPARATOR = False
