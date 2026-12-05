Here is what you do to start experimenting with SQLite without having to do a lot of tedious reading and configuration:

## Download The Code

- Get a copy of the prebuilt binaries for your machine, or get a copy of the sources and compile them yourself. Visit the download page for more information.

## Create A New Database

- At a shell or DOS prompt, enter: "**sqlite3 test.db**". This will create a new database named "test.db". (You can use a different name if you like.)
- Enter SQL commands at the prompt to create and populate the new database.
- Additional documentation is available here.

## Write Programs That Use SQLite

- Below is a simple TCL program that demonstrates how to use the TCL interface to SQLite. The program executes the SQL statements given as the second argument on the database defined by the first argument. The commands to watch for are the **sqlite3** command on line 7 which opens an SQLite database and creates a new object named "**db**" to access that database, the use of the eval method on the **db** object on line 8 to run SQL commands against the database, and the closing of the database connection on the last line of the script.

```
01  #!/usr/bin/tclsh
02  if {$argc!=2} {
03    puts stderr "Usage: %s DATABASE SQL-STATEMENT"
04    exit 1
05  }
06  package require sqlite3
07  sqlite3 db [lindex $argv 0]
08  db eval [lindex $argv 1] x {
09    foreach v $x(*) {
10      puts "$v = $x($v)"
11    }
12    puts ""
13  }
14  db close
```
