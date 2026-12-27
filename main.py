import tkinter as tk
from ui.application import Application
from ui.typefaces import load_fonts
def main():
    load_fonts()
    root = tk.Tk()
    Application(root)
    root.mainloop()


if __name__ == "__main__":
    main()
