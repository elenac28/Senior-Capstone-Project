# Project Breakout

A simple browser-based breakout game built with Flask backend and JavaScript Canvas Frontend

[![CI](https://github.com/gaylore97/CMSC-495-Browser-Game/actions/workflows/ci.yml/badge.svg)](https://github.com/gaylore97/CMSC-495-Browser-Game/actions/workflows/ci.yml)

## Goals (week 2) ##
- Minimum gameplay loop (paddle, ball, walls)
- Single test, verify proper behavior
- Ball moves as expected
- Paddle responds to input (AD/arrows)
- Game resets on fail
- Flask app presents page properly
- Smoke test passes

## Project Structure ##
breakoutgame/
├── app.py
├── templates/
│ └── index.html
├── static/
│ ├── game.js
│ └── style.css
├── tests/
│ └── test_game.py
└── requirements.txt


## How to Run ##
1. Create virtual env in vscode:
python -m venv venv
source venv\Scripts\activate
2. install dependecies
3. run the app
flask run
visit http://127.0.0.1:5000 in your browser

## Team Roles ##

Game physics & collisions:

Flask API & database:

UI, accessibility, and keyboard input:

QA & build shepherd:

## Python dependencies ##
Flask 3.0.0
pytest 8.0.0


