# Render from the repository root with the locked project environment on PATH.
Output examples/demo.gif
Require airlint
Set Shell "bash"
Set Width 1200
Set Height 620
Set FontSize 20
Set Framerate 12
Set TypingSpeed 35ms
Hide
Type "cd examples/telegraph-landing && export PS1='$ ' && clear"
Enter
Wait@30s /^\$$/
Show
Type "airlint check before.txt"
Enter
Wait@60s /^\$$/
Sleep 4s
Ctrl+L
Type "sed -n '3p' before.txt | airlint check --explain -"
Enter
Wait@60s /^\$$/
Sleep 5s
Ctrl+L
Type "sed -n '3p' after.txt"
Enter
Wait@10s /^\$$/
Type "airlint check after.txt"
Enter
Wait@60s /^\$$/
Sleep 4s
