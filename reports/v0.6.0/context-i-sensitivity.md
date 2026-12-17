# How one long task affected the larger-module comparison

Lane finished faster on two of six tasks and used fewer standard-rate credit equivalents on two. The median pair used 8.78% more process time and 10.69% more estimated credits with Lane. The six-task totals favoured Lane because the native survey-grid turn was much longer than the others. Both arms passed all six external grades and all six workflow checks.

The table reports percentage changes for Lane relative to native. Negative values favour Lane. The last column recomputes the aggregate change six times, omitting one different task pair at a time. This exploratory check followed the observation of the long native turn. The registered result retains all six pairs.

| Measure | Lane lower | All six | Median pair | Range after omitting one pair |
| --- | ---: | ---: | ---: | ---: |
| Total tokens | 1/6 | -0.388% | +30.586% | -5.405% to +26.825% |
| Uncached input and output | 2/6 | +6.798% | +12.853% | -8.438% to +28.691% |
| Standard-rate credit equivalent | 2/6 | -2.005% | +10.690% | -11.402% to +20.449% |
| Active time | 2/6 | -11.910% | +8.986% | -16.831% to +11.860% |
| Process time | 2/6 | -10.596% | +8.779% | -15.240% to +11.583% |

The survey-grid pair took 117.17 seconds for native and 60.20 seconds for Lane. Native had two unsuccessful shell commands within its single turn. Without this pair, Lane would have used 11.58% more process time, 20.45% more estimated credits and 26.83% more tokens. A single observation per arm on each of six private tasks cannot establish a general performance advantage.

See the [full paired results](interactive/context-i-safe.csv) and the [setup and source observations](interactive/context-i-reads.csv).
