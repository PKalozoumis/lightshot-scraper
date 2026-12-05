# 📸 Lightshot Scraper

This script navigates [Lightshot's](https://prnt.sc/) list of publicly uploaded screenshots.

Lightshot was a staple of old internet culture, often used in platforms (e.g. games) with no image support. People would take a screenshot of whatever they wanted to share using Lightshot's convenient snipping-based tool. Then, you could upload it directly to Lightshot's servers, giving you a publicly accessible URL that you could share with your friends.

While convenient, this means that all these images are still publicly available after all these years. All you need is the URL. It has become a fun game to type a random string of characters on the address bar and see what ancient internet relic you would unearth.

> [!WARNING]
> This script was made for **educational purposes**. It, and others similar to it, should not be abused in any way. I am also not responsible for whatever cursed image may pop up. Viewer discretion is advised.

# How it Works

### URL generation
- Each legacy Lightshot URL consists of the base (`https://prnt.sc/`) and a random string of alphanumeric characters (e.g. ``).

- This means there is a way to programmatically traverse the list of URLs, by assigning a number to each string a vice-versa, then incrementing said number. 

- We have 36 possible characters, 26 lowercase letters and 10 numbers, so we represent them using 6-digit, base-36 numbers.

- For this, I use their ASCII ranges of 48-57 and 97-122 respectively to convert each character into a number in 0-35

- I then apply a positional weight in the string using powers of 36. The inverse process is used to convert the number back into a string.

### Additional features

- **Fake user agents** are used to evade bot detection

- You can start the traversal process **from any point**, by giving either a number of a 6-character code

- You can keep track of **multiple states**, starting from different points in the URL space. Their checkpoints are stored in `state.json` and each one has its own screenshot folder. On startup, you can choose which state to resume from.

- The crawler can be **stopped at any time** using Ctrl + C, and it will remember your checkpoints the next time 

- Enable **random mode** to get a completely random image

- An **interactive mode**, where the screenshot is shown as soon as it is downloaded!

- If you're tired of using the script, simply wipe all the logs, errors, photos and states using the **clean** option

# How to Run

First, clone this repository and enter the directory:
```bash
git clone git@github.com:PKalozoumis/lightshot-scraper.git

cd lightshot-scraper
```

This project uses uv for Python dependencies. It is highly recommended that you install it first by following the [official instructions](https://docs.astral.sh/uv/getting-started/installation/#__tabbed_1_1).

Once installed, create the virtual environment. This will download Python 3.12, if you don't have it already, and install all the required packages:
```shell
uv sync
```

Remember to activate the environment:
```shell
source .venv/bin/activate
```


### Execution examples
Running the script as is simply runs the default profile, which begins traversal from `36^5` (`"100000"`). This is because all URLs from `"000000"` to `"0zzzzz"` are actually empty:

```shell
python main.py
```

Begin the traversal with the default profile, but from a new starting point. This can be done at any point, even if the profile has a previously saved position:
```shell
# Using URL string
python main.py -s 0zzef3

# Using number
python main.py -n 50
```

Create or resume a different profile from the default:
```shell
# New state, but it starts from the same place as "default"
python main.py --state test

# Start the new state from a new position
# Now you can keep track of two exploration points
python main.py --state test -s 0zzef3
```

To enable interactive mode, use the `-i` option. This will show each screenshot as it is downloaded:

```shell
python main.py -i
```

Enable random mode, which returns one random image and exits. You can optionally combine it with interactive mode:
```shell
python main.py -r

# Can also be interactive
python main.py -ri
```

Delete all generated files, including configuration:
```shell
python main.py -c
```
