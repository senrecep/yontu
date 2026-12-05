refactor(db): move connection setup into one function

Three modules opened their own database connection with slightly different settings. Two of them set a timeout of 30 seconds and the third set none, which is why the nightly import sometimes hung until the job was killed.

open_connection() in db/conn.py now builds every connection. It reads the timeout from the config and uses 30 seconds when the value is missing. The three modules call it instead of their own code.

No behaviour change for the two modules that already had a timeout. The import job now fails after 30 seconds instead of hanging.
