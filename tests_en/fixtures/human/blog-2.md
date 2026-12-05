# What broke when we moved to UTC

Our servers ran on local time for six years. In March we switched them to UTC, and I want to write down what went wrong, because most of it was not what we expected.

The code was fine. We had stored timestamps in UTC from the start, and the few places that formatted dates for people already converted them. What broke were the cron jobs. A backup that ran at 02:00 local time now ran at 02:00 UTC, which is the middle of our busiest hour. Nobody had written down why the jobs ran when they did, so we had to work it out from old chat logs.

The second surprise was the log files. Our support team searches logs by the time a customer gives them, and customers give local time. For two weeks every search started with someone doing arithmetic in their head. We fixed that by printing both times on every log line, which we should have done years ago.

If I did it again, I would list every scheduled job first, with the reason for its time, and only then change the clock.
