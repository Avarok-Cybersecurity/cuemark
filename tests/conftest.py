"""The differential tests compare cuemark with pysrt 1.1.2 and need it installed. Where it is
not (the golden and upstream-suite environments, which must report no skips), those modules
are not collected; the differential CI job installs pysrt and names them, and pytest fails
there if nothing ran."""

import importlib.util

collect_ignore = ([] if importlib.util.find_spec('pysrt')
                  else ['test_differential.py', 'test_differential_hooks.py'])
