# Why I stopped using a database for my reading list

For four years I kept my reading list in a small SQLite database with a web page in front of it. Last month I moved it to a plain text file, one book per line, and I don't miss the old setup.

The database made sense when I started. I wanted to sort by date, count pages per year and tag books by topic. In practice I ran those queries maybe twice a year. What I did every week was add a book or mark one as finished, and for that I had to start a local server and open a browser tab.

The text file takes two seconds to open. Each line has the date I finished the book, the title and the author, separated by tabs. When I want a count, I run a short awk command. It took me ten minutes to write and I keep it in a note.

I lost the tags. I thought I would miss them, but I never looked at them anyway. The one thing I kept from the old system is a backup: the file sits in a git repository and I push it when I remember.
