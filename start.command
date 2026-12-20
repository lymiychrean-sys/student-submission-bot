#!/bin/zsh -il
# Double-click to open the dashboard and mark new submissions.
cd "${0:A:h}"
clear
print -P "%F{yellow}"
cat <<'PIP'
            .
           / \
      ----'   '----
       '.  | |  .'      Hi, I'm Lumi!
         )     (        Let's mark some homework.
        /  .^.  \
       /.-'   '-.\
PIP
print -P "%f"
mkdir -p work
if lsof -nP -iTCP:8765 -sTCP:LISTEN >/dev/null; then
  open http://127.0.0.1:8765
else
  uv run python dashboard/app.py > work/dashboard.log 2>&1 &
fi
claude "grade new submissions"
