"""Test-only shim: makes ``import pysrt`` and ``import pysrt.<module>`` resolve to
cuemark's modules, so pysrt's own test suite runs unmodified against cuemark
(compat/run-upstream-suite.sh). It is not shipped in the wheel."""

import sys

import cuemark

for _name in ('comparablemixin', 'compat', 'srtexc', 'srtfile', 'srtitem', 'srttime',
              'version'):
    sys.modules['pysrt.' + _name] = getattr(cuemark, _name)
sys.modules['pysrt'] = cuemark
