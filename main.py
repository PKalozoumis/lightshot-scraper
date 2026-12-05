from bs4 import BeautifulSoup, Tag
import requests
from fake_useragent import UserAgent
import json
import os
import datetime
import sys
import argparse
import re
import random
import tkinter as tk
from PIL import Image, ImageOps, ImageTk
from rich.console import Console
import shutil

console = Console()

class ImgurError(Exception):
	pass

class LightshotError(Exception):
	pass

class Session:

	name: str
	useragent: str
	lightshot_url: str | None
	lightshot_resp: requests.Response | None
	imgur_url: str | None
	imgur_resp: requests.Response | None

	def __init__(self):
		self.name = f"Session_{datetime.datetime.now().strftime('%Y_%m_%d_%H_%M_%S')}"
		self.file = open(f"sessions/{self.name}.txt", "w")

		self._useragent_generator = UserAgent(
			browsers=["Chrome", "firefox"],
			os=["Windows", "Macos", "Linux", "Android"],
			fallback = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
		)
		self.useragent=""
		self.lightshot_url = None
		self.lightshot_resp = None
		self.imgur_url = None
		self.imgur_resp = None

	def __post__init__(self):
		self.write(f"{self.name} [current_image = {current_image}, state = {args.state}]\n==========================================================================================\n")

	def write(self, msg: str, *, print_msg: bool = True, level: str = "info"):

		color = "green" if level == "ok" else "blue" if level == "info" else "yellow" if level == "warn" else "red"

		if print_msg:
			console.print(f"[{color}]{msg}[/{color}]")
		sess.file.write(timestamp() + msg + "\n")

	def refresh_useragent(self):
		self.useragent = self._useragent_generator.random

	def close(self):
		self.file.close()

#=======================================================================================================

#6 characters, from an alphabet of 36 letters (26 latin + 10 numbers)
#lowercase ascii: 97-122
#numbers: 48-57

def int_to_img(num):

	#0->lsd
	#5->msd
	digits = [0, 0, 0, 0, 0, 0]
	res = ""

	for i in range(5, -1, -1):
		digits[i] = num // 36**i
		num %= 36**i

	for d in digits:
		if d <= 9:
			res += str(d)
		elif d <= 35:
			res += chr(d + 87)

	return res[::-1]

#=======================================================================================================

def img_to_int(img_str):

	if len(img_str) != 6:
		raise Exception("Image ID must be 6 characters long")

	res = 0

	for i, char in enumerate(img_str):
		ascii = ord(char)

		if ascii >= 48 and ascii <= 57:
			res += (ascii - 48)*36**(5-i)
		elif ascii >= 97 and ascii <= 122:
			res += (ascii - 87)*36**(5-i)

	return res

#=======================================================================================================

def save_state(state_str, current_image):

	saved_state = None

	if os.path.exists("state.json"):
		with open("state.json", "r", encoding="utf-8") as f:
			saved_state = json.load(f)

		saved_state[state_str] = {"img": current_image}
	else:
		saved_state= {state_str:{"img": current_image}}
	
	with open("state.json", "w", encoding="utf-8") as f:
		f.write(json.dumps(saved_state, indent="\t"))

#=======================================================================================================

def load_state(state_name: str):

	state = None

	#Images from 000000 to 0zzzzz are invalid
	default_state = {"img": img_to_int("100000")}

	if os.path.exists("state.json"):
		with open("state.json", "r", encoding="utf-8") as f:
			state = json.load(f)
			state = state.get(state_name, default_state)
	else:
		state = default_state

	return state

#=======================================================================================================

def timestamp():
	return f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "

#=======================================================================================================


def write_error(sess: Session, errtype: str, current_image: int, current_image_name: str, random_mode: bool):

	with open(("random_" if random_mode else "") + "error_state.json", "w", encoding="utf-8") as f:

		if errtype == "lightshot":
			sess.write(f"Lightshot error occured at image {current_image_name}.png!", level="err")

			f.write(json.dumps({
				"type": "lightshot",
				"image": current_image_name,
				"status": sess.lightshot_resp.status_code if hasattr(sess.lightshot_resp, "status_code") else None,
				"lightshot_url": sess.lightshot_url,
				"lightshot_headers": dict(sess.lightshot_resp.headers) if hasattr(sess.lightshot_resp, "headers") else None
			},
			indent="\t"))

		elif errtype == "imgur":
			sess.write(f"Imgur error occured at image {current_image_name}.png!", level="err")
			f.write(json.dumps({
				"type": "imgur",
				"image": current_image,
				"status": sess.imgur_resp.status_code,
				"lightshot_url": sess.imgur_url,
				"imgur_url": sess.imgur_url,
				"lightshot_headers": dict(sess.lightshot_resp.headers),
				"imgur_headers": dict(sess.imgur_resp.headers)
			},
			indent="\t"))

#=======================================================================================================

def request_lightshot_page(sess: Session, img: str) -> tuple[requests.Response, str]:

	try:
		headers =  {
			"User-Agent": sess.useragent,
			"authority": "prnt.sc",
			"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
			"Accept-Encoding": "gzip, deflate, br, zstd",
			"Accept-Language": "en-US",
			"Cache-Control": "max-age=0",
			"Priority": "u=0, i"
		}

		sess.lightshot_url = "https://prnt.sc/" + img

		sess.lightshot_resp = requests.get(sess.lightshot_url, headers=headers)
		sess.lightshot_resp.raise_for_status()

		return sess.lightshot_resp, current_image_name
	
	except Exception:
		raise LightshotError

#=======================================================================================================

def request_imgur_image(sess: Session, img: Tag) -> bytes | None:

	sess.imgur_url = img.get("src")

	try:
		sess.imgur_resp = requests.get(sess.imgur_url, headers={
			'Accept': 'image/png',
			"User-Agent": sess.useragent,
			"Referer": "https://imgur.com/"
		})

		# This image is missing or forbidden in Imgur and there is nothing we can do but skip it
		if sess.imgur_resp.status_code in [403, 404]:
			return None

		#For unknown errors, raise exception
		sess.imgur_resp.raise_for_status()

		return sess.imgur_resp.content
	
	except Exception:
		raise ImgurError

#=======================================================================================================

def show_image(fname):
	w = 900
	h = 700

	root = tk.Tk()
	root.title(fname)

	#x = (root.winfo_screenwidth() - w) // 2
	#y = (root.winfo_screenheight() - h) // 2
	x = 0
	y = 0

	root.geometry(f"{w}x{h}+{x}+{y}")
	root.resizable(False, False)

	proceed = False

	def click_listener():
		nonlocal proceed
		proceed = True
		root.destroy()

	tk.Button(
		root,
		text="Proceed",
		font=("Arial", 20, "bold"),
		padx=30,
		pady=10,
		command=click_listener,
	).pack(side="bottom", pady=10)

	img = ImageOps.contain(Image.open(fname), (w, h - 50), Image.LANCZOS)
	photo = ImageTk.PhotoImage(img)
	tk.Label(root, image=photo).pack(expand=True)

	root.mainloop()
	return proceed

#=======================================================================================================

if __name__ == "__main__":

	#Argument parsing
	#----------------------------------------------------------------------------------------------------------------
	parser = argparse.ArgumentParser(description='Lightshot scraper', allow_abbrev=False)
	parser.add_argument("--state", dest="state", help="Name of the state to resume from. Defaults to 'default', which starts from image 100000", action="store", default="default")

	gr = parser.add_mutually_exclusive_group()
	gr.add_argument('-s', '--str',
		help="The starting point of the traversal process, as a 6-character string", type=str,
		action=argparse._StoreAction, default=None
	)
	gr.add_argument('-n', '--num',
		help="The starting point of the traversal process, as a number", type=int,
		action=argparse._StoreAction, default=None
	)

	parser.add_argument("-i", "--interactive", help="See every image in a window after it downloads", action="store_true", default=False)
	parser.add_argument("-r", "--random", help="Get a random image and return", action="store_true", default=False)
	parser.add_argument("-c", "--clear", help="Restore to factory settings and exit", action="store_true", default=False)

	args = parser.parse_args()

	if args.clear:
		shutil.rmtree("images", ignore_errors=True)
		shutil.rmtree("sessions", ignore_errors=True)
		shutil.rmtree("random", ignore_errors=True)
		if os.path.exists("state.json"): os.remove("state.json")
		if os.path.exists("random_state.json"): os.remove("random_state.json")
		if os.path.exists("error_state.json"): os.remove("error_state.json")
		sys.exit()

	#Initialization
	#----------------------------------------------------------------------------------------------------------------
	os.makedirs(f"images/{args.state}", exist_ok=True)
	os.makedirs("sessions", exist_ok=True)
	if args.random:
		os.makedirs("random", exist_ok=True)
	
	sess = Session()
	state = load_state(args.state)

	#Decide what should be the first image

	if args.random:
		#The first 36**5 numbers are invalid
		current_image = random.randrange(36**5, 36**6-1)
	else:
		if args.str is not None:
			current_image = img_to_int(args.str)
		elif args.num is not None:
			current_image = args.num
		else:
			current_image = state["img"]

	#Main loop
	#----------------------------------------------------------------------------------------------------------------
	try:
		while(True):
			#Set to true when the current image should be ignored
			#This is so that random mode can know when to retry for a new image
			random_should_continue = False

			#Inner try is for random mode, so that it can retry on exceptions
			try:
				sess.refresh_useragent()
				current_image_name = int_to_img(current_image)
				
				resp, current_image_name = request_lightshot_page(sess, current_image_name)

				#Parse the screenshot from the page
				soup = BeautifulSoup(resp.text, "html.parser")
				img = soup.select_one("#screenshot-image")

				#Check if the URL points to the missing image placeholder
				if img is None or re.match(r"//st\.prntscr\.com/\d{4}/\d{2}/\d{2}/\d{4}/img/0_173a7b_211be8ff\.png", img.get("src")):
					sess.write(f"Missing image {current_image_name}.png", level="warn")
					random_should_continue = True

				elif img_data := request_imgur_image(sess, img):
					sess.write(f"Saving image {current_image_name}.png...", level="ok")

					#Write image to disk
					if not args.random:
						fname = f"images/{args.state}/{current_image:010d}_{current_image_name}.png"
						with open(fname, "wb") as f:
							f.write(sess.imgur_resp.content)

						if args.interactive and not show_image(fname):
							raise KeyboardInterrupt

					#Random mode
					else:
						items = os.listdir("random")
						files = [item for item in items if os.path.isfile(os.path.join("random", item))]

						fname = f"random/{len(files):04}_{current_image_name}.png"
						with open(fname, "wb") as f:
							f.write(sess.imgur_resp.content)

						#If we pressed "reroll", we try for a new image 
						if args.interactive and show_image(fname):
							random_should_continue = True
				else:
					sess.write(f"Skipping image {current_image_name}.png (ERROR {sess.imgur_resp.status_code})", level="warn")
					random_should_continue = True

				#Random mode only runs for one image
				#...but it keeps retrying until it gets a valid one
				if args.random:
					if random_should_continue:
						current_image = random.randrange(36**5, 36**6-1)
						continue
					sys.exit()
				
				current_image += 1
			
			except KeyboardInterrupt as e:
				raise e
			except Exception as e:
				if args.random:
					continue
				raise e

	#Exceptions
	#----------------------------------------------------------------------------------------------------------------

	except LightshotError:
		write_error(sess, "lightshot", current_image, current_image_name, args.random)
	except ImgurError:
		write_error(sess, "imgur", current_image, current_image_name, args.random)
	except KeyboardInterrupt:
		sess.write("Crawler stopped. Saving state...", level="info")
	finally:
		save_state(args.state, current_image - 1 if current_image > 0 else 0)
		sess.close()