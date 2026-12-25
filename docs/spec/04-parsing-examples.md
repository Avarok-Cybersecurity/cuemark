# Parsing examples

Generated in the lab from pysrt 1.1.2 on CPython 3.12.16 with `SubRipFile.from_string(src)` (default `ERROR_PASS`),
then `write_into(io.StringIO())` for the re-serialised form. Inputs are written as Python string literals.
Each item is shown as `(index, start, end, position, text)` with times as `str()`; `eol` is the detected value.
ERROR_RAISE shows what `from_string(src, error_handling=2)` raises, if anything.

## canonical LF

Input: `'1\n00:00:01,000 --> 00:00:02,500\nHello\n\n2\n00:00:03,000 --> 00:00:04,000\nWorld\n'`

* eol: `'\n'`, items: 2
  * `(1, 00:00:01,000, 00:00:02,500, '', 'Hello')`
  * `(2, 00:00:03,000, 00:00:04,000, '', 'World')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nHello\n\n2\n00:00:03,000 --> 00:00:04,000\nWorld\n\n'`

## canonical CRLF

Input: `'1\r\n00:00:01,000 --> 00:00:02,500\r\nHello\r\n\r\n2\r\n00:00:03,000 --> 00:00:04,000\r\nWorld\r\n'`

* eol: `'\r\n'`, items: 2
  * `(1, 00:00:01,000, 00:00:02,500, '', 'Hello')`
  * `(2, 00:00:03,000, 00:00:04,000, '', 'World')`
* ERROR_RAISE: no error
* write_into: `'1\r\n00:00:01,000 --> 00:00:02,500\r\nHello\r\n\r\n2\r\n00:00:03,000 --> 00:00:04,000\r\nWorld\r\n\r\n'`

## classic Mac CR

Input: `'1\r00:00:01,000 --> 00:00:02,500\rHello\r\r2\r00:00:03,000 --> 00:00:04,000\rWorld\r'`

* eol: `'\r'`, items: 2
  * `(1, 00:00:01,000, 00:00:02,500, '', 'Hello')`
  * `(2, 00:00:03,000, 00:00:04,000, '', 'World')`
* ERROR_RAISE: no error
* write_into: `'1\r00:00:01,000 --> 00:00:02,500\rHello\r\r2\r00:00:03,000 --> 00:00:04,000\rWorld\r\r'`

## no trailing newline

Input: `'1\n00:00:01,000 --> 00:00:02,500\nHello'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'Hello')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nHello\n\n'`

## two text lines

Input: `'1\n00:00:01,000 --> 00:00:02,500\nLine one\nLine two\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'Line one\nLine two')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nLine one\nLine two\n\n'`

## blank line inside text

Input: `'1\n00:00:01,000 --> 00:00:02,500\nA\n\nB\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A')`
* ERROR_RAISE: `InvalidItem(5, 'B\n')`
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\n\n'`

## missing blank between cues

Input: `'1\n00:00:01,000 --> 00:00:02,500\nA\n2\n00:00:03,000 --> 00:00:04,000\nB\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A\n2\n00:00:03,000 --> 00:00:04,000\nB')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\n2\n00:00:03,000 --> 00:00:04,000\nB\n\n'`

## many blank lines

Input: `'\n\n\n1\n00:00:01,000 --> 00:00:02,500\nA\n\n\n\n2\n00:00:03,000 --> 00:00:04,000\nB\n\n\n'`

* eol: `'\n'`, items: 2
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A')`
  * `(2, 00:00:03,000, 00:00:04,000, '', 'B')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\n\n2\n00:00:03,000 --> 00:00:04,000\nB\n\n'`

## whitespace-only separator

Input: `'1\n00:00:01,000 --> 00:00:02,500\nA\n \t \n2\n00:00:03,000 --> 00:00:04,000\nB\n'`

* eol: `'\n'`, items: 2
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A')`
  * `(2, 00:00:03,000, 00:00:04,000, '', 'B')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\n\n2\n00:00:03,000 --> 00:00:04,000\nB\n\n'`

## nbsp separator

Input: `'1\n00:00:01,000 --> 00:00:02,500\nA\n\xa0\n2\n00:00:03,000 --> 00:00:04,000\nB\n'`

* eol: `'\n'`, items: 2
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A')`
  * `(2, 00:00:03,000, 00:00:04,000, '', 'B')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\n\n2\n00:00:03,000 --> 00:00:04,000\nB\n\n'`

## no index

Input: `'00:00:01,000 --> 00:00:02,500\nA\n'`

* eol: `'\n'`, items: 1
  * `(None, 00:00:01,000, 00:00:02,500, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'None\n00:00:01,000 --> 00:00:02,500\nA\n\n'`

## text index

Input: `'intro\n00:00:01,000 --> 00:00:02,500\nA\n'`

* eol: `'\n'`, items: 1
  * `('intro', 00:00:01,000, 00:00:02,500, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'intro\n00:00:01,000 --> 00:00:02,500\nA\n\n'`

## index with spaces

Input: `'  7  \n00:00:01,000 --> 00:00:02,500\nA\n'`

* eol: `'\n'`, items: 1
  * `(7, 00:00:01,000, 00:00:02,500, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'7\n00:00:01,000 --> 00:00:02,500\nA\n\n'`

## float index

Input: `'1.0\n00:00:01,000 --> 00:00:02,500\nA\n'`

* eol: `'\n'`, items: 1
  * `('1.0', 00:00:01,000, 00:00:02,500, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1.0\n00:00:01,000 --> 00:00:02,500\nA\n\n'`

## BOM in string

Input: `'\ufeff1\n00:00:01,000 --> 00:00:02,500\nA\n'`

* eol: `'\n'`, items: 1
  * `('\ufeff1', 00:00:01,000, 00:00:02,500, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'\ufeff1\n00:00:01,000 --> 00:00:02,500\nA\n\n'`

## period ms separator

Input: `'1\n00:00:01.000 --> 00:00:02.500\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\n\n'`

## short fields

Input: `'1\n0:0:1,5 --> 0:0:2,50\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,005, 00:00:02,050, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,005 --> 00:00:02,050\nA\n\n'`

## overflow fields

Input: `'1\n00:00:75,1500 --> 00:90:00,000\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:01:16,500, 01:30:00,000, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:01:16,500 --> 01:30:00,000\nA\n\n'`

## negative field

Input: `'1\n-00:00:01,000 --> 00:00:02,000\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,000, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,000\nA\n\n'`

## no milliseconds

Input: `'1\n00:00:01 --> 00:00:02\nA\n'`

* eol: `'\n'`, items: 0
* ERROR_RAISE: `InvalidTimeString(3, '1\n00:00:01 --> 00:00:02\nA\n')`
* write_into: `''`

## short arrow

Input: `'1\n00:00:01,000 -> 00:00:02,000\nA\n'`

* eol: `'\n'`, items: 0
* ERROR_RAISE: `InvalidItem(3, '1\n00:00:01,000 -> 00:00:02,000\nA\n')`
* write_into: `''`

## no spaces around arrow

Input: `'1\n00:00:01,000-->00:00:02,000\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,000, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,000\nA\n\n'`

## triple-dash arrow

Input: `'1\n00:00:01,000 ---> 00:00:02,000\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,000, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,000\nA\n\n'`

## two arrows

Input: `'1\n00:00:01,000 --> 00:00:02,000 --> 00:00:03,000\nA\n'`

* eol: `'\n'`, items: 0
* ERROR_RAISE: `InvalidItem(3, '1\n00:00:01,000 --> 00:00:02,000 --> 00:00:03,000\nA\n')`
* write_into: `''`

## coordinates

Input: `'1\n00:00:01,000 --> 00:00:02,000 X1:100 X2:200 Y1:10 Y2:20\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,000, 'X1:100 X2:200 Y1:10 Y2:20', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,000 X1:100 X2:200 Y1:10 Y2:20\nA\n\n'`

## webvtt settings

Input: `'1\n00:00:01.000 --> 00:00:02.000 align:start position:10%\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,000, 'align:start position:10%', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,000 align:start position:10%\nA\n\n'`

## tab before position

Input: `'1\n00:00:01,000 --> 00:00:02,000\tX1:1\nA\n'`

* eol: `'\n'`, items: 0
* ERROR_RAISE: `InvalidTimeString(3, '1\n00:00:01,000 --> 00:00:02,000\tX1:1\nA\n')`
* write_into: `''`

## junk glued to end

Input: `'1\n00:00:01,000 --> 00:00:02,000abc\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,000, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,000\nA\n\n'`

## empty end

Input: `'1\n00:00:01,000 -->\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:00,000, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:00,000\nA\n\n'`

## empty text

Input: `'1\n00:00:01,000 --> 00:00:02,500\n\n2\n00:00:03,000 --> 00:00:04,000\nB\n'`

* eol: `'\n'`, items: 2
  * `(1, 00:00:01,000, 00:00:02,500, '', '')`
  * `(2, 00:00:03,000, 00:00:04,000, '', 'B')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\n\n2\n00:00:03,000 --> 00:00:04,000\nB\n\n'`

## index only

Input: `'1\n\n2\n00:00:03,000 --> 00:00:04,000\nB\n'`

* eol: `'\n'`, items: 1
  * `(2, 00:00:03,000, 00:00:04,000, '', 'B')`
* ERROR_RAISE: `InvalidItem(1, '1\n')`
* write_into: `'2\n00:00:03,000 --> 00:00:04,000\nB\n\n'`

## trailing spaces in text

Input: `'1\n00:00:01,000 --> 00:00:02,500\nA   \n  B\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A\n  B')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\n  B\n\n'`

## tags kept in text

Input: `'1\n00:00:01,000 --> 00:00:02,500\n<i>Hi</i> {\\an8}there\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', '<i>Hi</i> {\\an8}there')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\n<i>Hi</i> {\\an8}there\n\n'`

## form feed in text

Input: `'1\n00:00:01,000 --> 00:00:02,500\nA\x0cB\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A\nB')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\nB\n\n'`

## U+2028 in text

Input: `'1\n00:00:01,000 --> 00:00:02,500\nA\u2028B\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A\nB')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\nB\n\n'`

## lone CR in LF file

Input: `'1\n00:00:01,000 --> 00:00:02,500\nA\rB\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A\nB')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\nB\n\n'`

## mixed EOL, LF first

Input: `'1\n00:00:01,000 --> 00:00:02,500\r\nA\r\n\r\n2\r\n00:00:03,000 --> 00:00:04,000\r\nB\r\n'`

* eol: `'\n'`, items: 2
  * `(1, 00:00:01,000, 00:00:02,500, '', 'A')`
  * `(2, 00:00:03,000, 00:00:04,000, '', 'B')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,500\nA\n\n2\n00:00:03,000 --> 00:00:04,000\nB\n\n'`

## garbage file

Input: `'this is not\na subtitle file\n'`

* eol: `'\n'`, items: 0
* ERROR_RAISE: `InvalidItem(2, 'this is not\na subtitle file\n')`
* write_into: `''`

## empty

Input: `''`

* eol: `'\n'`, items: 0
* ERROR_RAISE: no error
* write_into: `''`

## whitespace only

Input: `' \n\t\n'`

* eol: `'\n'`, items: 0
* ERROR_RAISE: no error
* write_into: `''`

## big hours

Input: `'1\n100:00:00,000 --> 123:45:67,890\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 100:00:00,000, 123:46:07,890, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n100:00:00,000 --> 123:46:07,890\nA\n\n'`

## arabic-indic digits

Input: `'1\n٠٠:٠٠:٠١,٠٠٠ --> 00:00:02,000\nA\n'`

* eol: `'\n'`, items: 1
  * `(1, 00:00:01,000, 00:00:02,000, '', 'A')`
* ERROR_RAISE: no error
* write_into: `'1\n00:00:01,000 --> 00:00:02,000\nA\n\n'`

