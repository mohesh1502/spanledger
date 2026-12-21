# Spanledger

Measure busy time, idle gaps and peak concurrency from build intervals.

![CI](https://img.shields.io/github/actions/workflow/status/mohesh1502/spanledger/verify.yml?branch=main) ![License](https://img.shields.io/github/license/mohesh1502/spanledger) ![Release](https://img.shields.io/github/v/release/mohesh1502/spanledger)

![Spanledger offline report using synthetic data](preview.png)

## Quickstart

Which CI steps overlap? Feed Spanledger a JSON array of build intervals. Get exact active time, idle gaps, peak concurrency and each step’s time running alone. Open the self-contained report offline and uncheck steps to compare coverage.

    python3 spanledger.py example.json --html demo.html --max-busy 10400
    python3 -B -m unittest

Use Python 3.10+ on Linux. The runtime uses only the standard library. For the optional UI checks run browser.py with Playwright and Chrome installed.

Each row has exactly three keys. Use a printable stage label of 1–90 characters and integer start and end milliseconds on one shared clock, between 0 and 10^12. Times are half-open with end greater than start. Use up to 1,000 rows and 512,000 bytes. The input must be a trusted local regular file. Repeated labels represent separate intervals. Work sums durations. Busy counts overlapping time once. Elapsed spans the first start to the last end. Idle is elapsed minus busy. Removing an interval holds all other timestamps fixed. It cannot predict the effect of rescheduling dependencies.

The synthetic example has 10,400 ms of activity and 600 ms of idle time. Uncheck Package to see 9,300 ms. Exit 0 means within budget or unbounded, 1 means exceeded, 2 means invalid input or an I/O error. Choose a fresh output name. Reports include labels and timings. Inspect before sharing. MIT license.
