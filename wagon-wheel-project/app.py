"""
Wagon Wheel Cricket Analytics - Flask Backend
A complete application to visualize and analyze cricket batting patterns
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

# Flask Configuration
app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'wagon_wheel.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'wagon-wheel-secret-key-2024'

# Database
db = SQLAlchemy(app)

# ============================================================================
# DATABASE MODELS
# ============================================================================

class Match(db.Model):
