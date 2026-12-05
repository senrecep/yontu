feat(cli): add --since to the log command

The log command printed every entry in the file, which made it slow on servers that keep a year of logs. Most people only want the last day or two.

--since takes a date (2024-03-01) or a relative value (2d, 6h) and skips entries older than that. The default is unchanged, so existing scripts print the same output as before.

Relative values are counted from the time the command starts, not from the newest entry in the file. I went back and forth on this and picked the simpler rule; happy to change it if someone has a use for the other one.
