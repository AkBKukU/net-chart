#!/usr/bin/python3
# Python System
from pprint import pprint
import os
import json
import asyncio
import signal
import glob
import time
import datetime
from multiprocessing import Process
import subprocess
from collections import deque
import csv


# External Modules
from flask import Flask
from flask import request
from flask import send_file
from flask import redirect
from flask import make_response
from flask import send_from_directory
import logging




class WebInterface(object):
    """Web interface for managing rips

    """

    def __init__(self,settings=None):

        self.host_dir=os.path.realpath(__file__).replace(os.path.basename(__file__),"")

        self.app = Flask("PyDiscRip")
        self.app.logger.disabled = True
        #log = logging.getLogger('werkzeug')
        #log.disabled = True

        # Static content
        self.app.static_url_path='static'
        self.app.static_folder=self.host_dir + "static"
        self.app.add_url_rule('/','home', self.index)
        self.app.add_url_rule('/log','log', self.getLog)


        # Set headers for server
        self.app.after_request(self.add_header)

        self.host = "0.0.0.0"
        self.port = 5002



    def set_host(self,host_ip):
        self.host = host_ip

    def set_port(self,host_port):
        self.port = host_port


    def add_header(self,r):
        """
        Force the page cache to be reloaded each time
        """
        r.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        r.headers["Pragma"] = "no-cache"
        r.headers["Expires"] = "0"
        r.headers['Cache-Control'] = 'public, max-age=0'
        return r

    def index(self):
        """ Simple class function to send HTML to browser """

        logs = glob.glob(f"logs/*.csv")
        pprint(logs)
        html = ""
        for log in logs:
            filename=log.replace("logs/","")
            html+=f"<a href=/?log={filename}>{filename}</a>"


        with open("static/uplot.html", newline='') as htmlfile:
            return htmlfile.read()+html


    def getLog(self):
        data=[[],[]]
        log = request.args.get('log')
        with open(f"logs/{log}", newline='') as csvfile:
            spamreader = csv.reader(csvfile, delimiter=',')
            for row in spamreader:
                data[0].append(row[0])
                data[1].append(row[1])

        return json.dumps(data)



    async def start(self):
        """ Run Flask in a process thread that is non-blocking """
        print("Starting Flask")
        self.web_thread = Process(target=self.app.run,
            kwargs={
                "host":self.host,
                "port":self.port,
                "debug":True,
                "use_reloader":False
                }
            )
        self.web_thread.start()

    def stop(self):
        """ Send SIGKILL and join thread to end Flask server """
        if hasattr(self, "web_thread") and self.web_thread is not None:
            self.web_thread.terminate()
            self.web_thread.join()


global loop_state
global server
loop_state = True
server = None


async def asyncLoop():
    """ Blocking main loop to provide time for async tasks to run"""
    print('Blocking main loop')
    global loop_state
    while loop_state:

        param = '-n' if os.sys.platform.lower()=='win32' else '-c'
        hostname = "cox.com"
        response = os.system(f"ping {param} 1 {hostname}")
        timestamp=datetime.datetime.now().strftime("%Y-%m-%d")
        with open(f"logs/{timestamp}_InternetStatus.csv",'ab+') as f:
            f.write(f"{datetime.datetime.now().strftime('%s')},{response}\n".encode("utf-8"))

        latest=[]
        if os.path.exists("logs/Latest.csv"):
            with open("logs/Latest.csv","r+") as f:
                latest=deque(f, 1000)
        latest.append(f"{datetime.datetime.now().strftime('%s')},{response}\n")

        with open("logs/Latest.csv", "w+") as f:
            for line in latest:
                f.write(f"{line}")

        await asyncio.sleep(5)


def exit_handler(sig, frame):
    """ Handle CTRL-C to gracefully end program and API connections """
    global loop_state
    print('You pressed Ctrl+C!')
    loop_state = False
    server.stop()


async def startWeb(settings=None):

    # Internal Modules
    global server
    server = WebInterface()

    """ Start connections to async modules """

    # Setup CTRL-C signal to end programm
    signal.signal(signal.SIGINT, exit_handler)
    print('Press Ctrl+C to exit program')

    # Start async modules
    L = await asyncio.gather(
        server.start(),
        asyncLoop()
    )


try:
    if not os.path.exists("logs"):
        os.makedirs("logs")
except Exception as e:
    print(f"Error making directory: {path}")
    sys.exit(1)
asyncio.run(startWeb())
