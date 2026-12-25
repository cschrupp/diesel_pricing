# What had been seen before the plan was fixed

Nothing was tuned. Futures, cases, readings of the dollar limit, rules and the limits of what counts as useful are those of the [study of today's rule](../today/TUNING.md); the way the fund is held is the main design of the
[study of the fund in dollars](../dollar/TUNING.md).

1. The results of both studies were known: the fund in bolivianos against today's rule on these same futures, and the fund in dollars on monthly prices.
2. One trial of the whole program, 400 futures of root 555, to see that it works. Seen: most differences between the two ways of holding the fund were in missed payments, in favour of dollars. With 400 futures the 1% limit cannot be shown
   to hold unless at most one misses, so those verdicts say little.
3. Nothing was changed in the plan or the simulator after that trial. The tests use root 7.
4. The first full run (`20cce73ede8f6cdc`, code of `9f2a26b`) failed its check against the study of today's rule. The check was wrong, not the numbers: it read the fields of the two reports in a different order. Field by field all 264 rows
   were equal. Only the check was corrected, and the run was repeated, because the run's name covers all the code. The results had not been read before the correction, apart from that comparison.
