"""The ``srt``-compatible command-line tool (installed as ``cuemark``)."""

from __future__ import print_function

import argparse
import codecs
import os
import re
import shutil
import sys
from textwrap import dedent
from typing import Any, List, Optional, cast

from chardet import detect  # type: ignore[import-not-found,unused-ignore]

from cuemark.srtfile import SubRipFile
from cuemark.srttime import SubRipTime
from cuemark._streamio import codecs_open
from cuemark.version import VERSION_STRING


def underline(string: str) -> str:
    return '\x1b[4m%s\x1b[0m' % string


class TimeAwareArgumentParser(argparse.ArgumentParser):
    """An ArgumentParser that reads negative time offsets as positionals."""

    RE_TIME_REPRESENTATION = re.compile(r'^\-?(\d+[hms]{0,2}){1,4}$')

    def parse_args(self, args: Optional[List[str]] = None,  # type: ignore[override]
                   namespace: Optional[argparse.Namespace] = None) -> argparse.Namespace:
        escaped = list(sys.argv[1:] if args is None else args)
        for position, arg in enumerate(escaped):
            if self.RE_TIME_REPRESENTATION.match(arg):
                escaped.insert(position, '--')
                break
        return super(TimeAwareArgumentParser, self).parse_args(args=escaped, namespace=namespace)


class SubRipShifter(object):
    """The command-line program: parses arguments and runs one command."""

    BACKUP_EXTENSION = '.bak'
    RE_TIME_STRING = re.compile(r'(\d+)([hms]{0,2})')
    UNIT_RATIOS = {
        'ms': 1,
        '': SubRipTime.SECONDS_RATIO,
        's': SubRipTime.SECONDS_RATIO,
        'm': SubRipTime.MINUTES_RATIO,
        'h': SubRipTime.HOURS_RATIO,
    }
    DESCRIPTION = dedent("""\
        Srt subtitle editor

        It can either shift, split or change the frame rate.
    """)
    TIMESTAMP_HELP = "A timestamp in the form: [-][Hh][Mm]S[s][MSms]"
    SHIFT_EPILOG = dedent("""\

        Examples:
            1 minute and 12 seconds foreward (in place):
                $ srt -i shift 1m12s movie.srt

            half a second foreward:
                $ srt shift 500ms movie.srt > othername.srt

            1 second and half backward:
                $ srt -i shift -1s500ms movie.srt

            3 seconds backward:
                $ srt -i shift -3 movie.srt
    """)
    RATE_EPILOG = dedent("""\

        Examples:
            Convert 23.9fps subtitles to 25fps:
                $ srt -i rate 23.9 25 movie.srt
    """)
    LIMITS_HELP = "Each parts duration in the form: [Hh][Mm]S[s][MSms]"
    SPLIT_EPILOG = dedent("""\

        Examples:
            For a movie in 2 parts with the first part 48 minutes and 18 seconds long:
                $ srt split 48m18s movie.srt
                => creates movie.1.srt and movie.2.srt

            For a movie in 3 parts of 20 minutes each:
                $ srt split 20m 20m movie.srt
                => creates movie.1.srt, movie.2.srt and movie.3.srt
    """)
    FRAME_RATE_HELP = "A frame rate in fps (commonly 23.9 or 25)"
    ENCODING_HELP = dedent("""\
        Change file encoding. Useful for players accepting only latin1 subtitles.
        List of supported encodings: http://docs.python.org/library/codecs.html#standard-encodings
    """)
    BREAK_EPILOG = dedent("""\
        Break lines longer than defined length
    """)
    LENGTH_HELP = "Maximum number of characters per line"

    def __init__(self) -> None:
        self.output_file_path: Optional[str] = None

    def build_parser(self) -> TimeAwareArgumentParser:
        parser = TimeAwareArgumentParser(description=self.DESCRIPTION,
                                         formatter_class=argparse.RawTextHelpFormatter)
        parser.add_argument('-i', '--in-place', action='store_true', dest='in_place',
                            help="Edit file in-place, saving a backup as file.bak "
                                 "(do not works for the split command)")
        parser.add_argument('-e', '--output-encoding', metavar=underline('encoding'),
                            action='store', dest='output_encoding',
                            type=self.parse_encoding, help=self.ENCODING_HELP)
        parser.add_argument('-v', '--version', action='version',
                            version='%%(prog)s %s' % VERSION_STRING)
        subparsers = parser.add_subparsers(title='commands')

        shift_parser = subparsers.add_parser(
            'shift', help="Shift subtitles by specified time offset",
            epilog=self.SHIFT_EPILOG, formatter_class=argparse.RawTextHelpFormatter)
        shift_parser.add_argument('time_offset', action='store', metavar=underline('offset'),
                                  type=self.parse_time, help=self.TIMESTAMP_HELP)
        shift_parser.set_defaults(action=self.shift)

        rate_parser = subparsers.add_parser(
            'rate', help="Convert subtitles from a frame rate to another",
            epilog=self.RATE_EPILOG, formatter_class=argparse.RawTextHelpFormatter)
        rate_parser.add_argument('initial', action='store', type=float,
                                 help=self.FRAME_RATE_HELP)
        rate_parser.add_argument('final', action='store', type=float,
                                 help=self.FRAME_RATE_HELP)
        rate_parser.set_defaults(action=self.rate)

        split_parser = subparsers.add_parser(
            'split', help="Split a file in multiple parts",
            epilog=self.SPLIT_EPILOG, formatter_class=argparse.RawTextHelpFormatter)
        split_parser.add_argument('limits', action='store', nargs='+',
                                  type=self.parse_time, help=self.LIMITS_HELP)
        split_parser.set_defaults(action=self.split)

        break_parser = subparsers.add_parser(
            'break', help="Break long lines",
            epilog=self.BREAK_EPILOG, formatter_class=argparse.RawTextHelpFormatter)
        break_parser.add_argument('length', action='store', type=int,
                                  help=self.LENGTH_HELP)
        break_parser.set_defaults(action=self.break_lines)

        parser.add_argument('file', action='store')
        return parser

    def run(self, args: List[str]) -> None:
        self.arguments = self.build_parser().parse_args(args)
        if os.path.isfile(self.arguments.file):
            if self.arguments.in_place:
                self.create_backup()
            self.arguments.action()
        else:
            print('No such file', self.arguments.file)

    def parse_time(self, time_string: str) -> SubRipTime:
        negative = time_string.startswith('-')
        total = 0
        for digits, unit in self.RE_TIME_STRING.findall(time_string):
            total += int(digits) * self.UNIT_RATIOS[unit]
        return SubRipTime.from_ordinal(-total if negative else total)

    def parse_encoding(self, encoding_name: str) -> str:
        try:
            codecs.lookup(encoding_name)
        except LookupError as error:
            raise argparse.ArgumentTypeError(error.message)  # type: ignore[attr-defined]
        return encoding_name

    def normalize_encoding(self, encoding: Any) -> str:
        return cast(str, encoding.lower().replace('-', '_'))

    def shift(self) -> None:
        self.input_file.shift(milliseconds=self.arguments.time_offset.ordinal)
        self.input_file.write_into(self.output_file)

    def rate(self) -> None:
        ratio = self.arguments.final / self.arguments.initial
        self.input_file.shift(ratio=ratio)
        self.input_file.write_into(self.output_file)

    def split(self) -> None:
        limits = [0] + [limit.ordinal for limit in self.arguments.limits] + [None]
        root, extension = os.path.splitext(self.arguments.file)
        for number, (start, end) in enumerate(zip(limits[:-1], limits[1:]), 1):
            part = self.input_file.slice(starts_before=end, ends_after=start)
            part.shift(milliseconds=-start)
            part.clean_indexes()
            part.save(path='%s.%s%s' % (root, number, extension),
                      encoding=self.output_encoding)

    def break_lines(self) -> None:
        pattern = re.compile(r'(.{0,%s})(?:\s+|$)' % self.arguments.length)
        eol = self.input_file.eol
        for item in self.input_file:
            item.text = '\n'.join(pattern.findall(item.text))
            self.output_file.write(str(item).replace('\n', eol))

    def create_backup(self) -> None:
        backup_path = self.arguments.file + self.BACKUP_EXTENSION
        shutil.copy2(self.arguments.file, backup_path)
        self.output_file_path = self.arguments.file
        self.arguments.file = backup_path

    @property
    def output_encoding(self) -> str:
        return cast(str, self.arguments.output_encoding or self.input_file.encoding)

    @property
    def input_file(self) -> SubRipFile:
        if not hasattr(self, '_input_file'):
            with open(self.arguments.file, 'rb') as stream:
                detected = detect(stream.read())['encoding']
            self._input_file = SubRipFile.open(
                self.arguments.file, encoding=self.normalize_encoding(detected),
                error_handling=SubRipFile.ERROR_LOG)
        return self._input_file

    @property
    def output_file(self) -> Any:
        if not hasattr(self, '_output_file'):
            if self.output_file_path is None:
                self._output_file = sys.stdout
            else:
                self._output_file = codecs_open(self.output_file_path, 'w+',
                                                encoding=self.output_encoding)
        return self._output_file


def main() -> None:
    SubRipShifter().run(sys.argv[1:])


if __name__ == '__main__':
    main()
