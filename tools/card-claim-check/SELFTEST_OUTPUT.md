# Self-test of card-claim-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-11-30T19:35:29Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/46496845251
- Tested commit: b9727e73ae941e55243bf4c557205c1a9b42fed1
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
Traceback (most recent call last):
    ~~^^
  File "/usr/lib/python3.14/http/server.py", line 148, in server_bind
    socketserver.TCPServer.server_bind(self)
    ~~^^^^^^
  File "/usr/lib/python3.14/socketserver.py", line 478, in server_bind
    self.socket.bind(self.server_address)
    ~~^^^^^^^^^^^^^^^^^^^^^
socket.gaierror: [Errno -2] Name or service not known
~~~
