# Run from the repository root with airlint on PATH.
Output examples/english-demo.gif
Require airlint
Set Shell "bash"
Set Width 1220
Set Height 440
Set FontSize 21
Set Framerate 10
Set TypingSpeed 22ms
Hide
Type "export PS1='$ ' && clear"
Enter
Wait@10s /^\$$/
Show
Type "echo 'The sixth strict test starts at six.' | airlint check --lang en --backend rules -"
Enter
Wait@30s /^\$$/
Sleep 4s
Type "echo 'At six we begin the sixth of the strict tests.' | airlint check --lang en --backend rules -"
Enter
Wait@30s /^\$$/
Type "echo $?"
Enter
Sleep 4s
