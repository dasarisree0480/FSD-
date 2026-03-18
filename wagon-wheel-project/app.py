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
    """Match Model - Stores match information"""
    id = db.Column(db.Integer, primary_key=True)
    team_a = db.Column(db.String(100), nullable=False)
    team_b = db.Column(db.String(100), nullable=False)
    batsman = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default='active')  # active, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    shots = db.relationship('Shot', backref='match', lazy=True, cascade='all, delete-orphan')

    def get_statistics(self):
        """Calculate match statistics"""
        total_runs = sum(shot.runs for shot in self.shots)
        total_shots = len(self.shots)
        boundaries = len([s for s in self.shots if s.runs in [4, 6]])
        sixes = len([s for s in self.shots if s.runs == 6])
        
        return {
            'total_runs': total_runs,
            'total_shots': total_shots,
            'boundaries': boundaries,
            'sixes': sixes,
            'strike_rate': round((total_runs / total_shots * 100), 2) if total_shots > 0 else 0,
            'average': round(total_runs / total_shots, 2) if total_shots > 0 else 0
        }


class Shot(db.Model):
    """Shot Model - Stores individual shots/deliveries"""
    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('match.id'), nullable=False)
    angle = db.Column(db.Integer, nullable=False)  # 0-360 degrees
    runs = db.Column(db.Integer, nullable=False)   # 0, 1, 2, 4, 6
    bowler = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_shot_type(self):
        """Determine shot type based on runs"""
        if self.runs == 0:
            return 'dot'
        elif self.runs == 1:
            return 'single'
        elif self.runs == 2:
            return 'double'
        elif self.runs == 4:
            return 'boundary'
        elif self.runs == 6:
            return 'six'
        return 'single'


