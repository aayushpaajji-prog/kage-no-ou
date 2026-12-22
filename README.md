# Kage no Ō — King of Shadows

Kage no Ō is an offline chess game I built in Python. You can play a friend on the same computer, challenge a bot, or practice finding checkmate. The menus have carved wooden buttons, and the home screen uses a Hiroshige print.

## Play on Windows

1. Download `Kage_No_Ou_Compact.exe` (23.48 MB).
2. Double-click it to start the game. Python and the required packages are included.
3. Click **Play**. Choose **Local 1v1** to play a friend or **Play against bot** for a solo match.


## Run the source code

If you want to edit the game, download the source ZIP and install Python 3 with Tk support. On Windows:

1. Right-click the ZIP and choose **Extract All**.
2. Open the extracted folder that contains `main.py`.
3. Type `cmd` in the File Explorer address bar and press Enter.
4. Run these commands one at a time:

```bat
py -m pip install Pillow
py main.py
```

You only need to install Pillow once. Next time, just run `py main.py`.

## Things to try

- **Play against a bot.** Pick Easy, Medium, or Hard. Click a piece and then its destination, or drag it onto the square.
- **Try an opening.** Open **View guide** and step through the moves. If you're wondering “what happens if I take that pawn?”, you can start a game from that position and find out.
- **Practice checkmate.** Pick a random puzzle or set up your own position. The Hard bot plays the defending side.
- **Replay a match.** Choose **Save recording** after a game, then open **Match recordings**. Click a move on the scoresheet to see the board at that point. It's handy for figuring out exactly when you left your queen hanging.
- **Change the board.** Open **Settings** to switch the board finish and pieces, adjust move animations, or toggle sounds and legal-move highlights.
