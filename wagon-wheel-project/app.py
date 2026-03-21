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


# Create database tables
with app.app_context():
    db.create_all()


# ============================================================================
# FLASK ROUTES
# ============================================================================

@app.route('/')
def home():
    """Home Page - Display all matches"""
    matches = Match.query.all()
    return render_template('index.html', matches=matches)


@app.route('/create', methods=['GET', 'POST'])
def create_match():
    """Create Match Page - Form for new match"""
    if request.method == 'POST':
        team_a = request.form.get('team_a', '').strip()
        team_b = request.form.get('team_b', '').strip()
        batsman = request.form.get('batsman', '').strip()

        # Validation
        if not team_a or not team_b or not batsman:
            flash('All fields are required!', 'danger')
            return redirect(url_for('create_match'))

        if team_a.lower() == team_b.lower():
            flash('Teams must be different!', 'danger')
            return redirect(url_for('create_match'))

        if len(team_a) < 2 or len(team_b) < 2 or len(batsman) < 2:
            flash('Names must be at least 2 characters!', 'danger')
            return redirect(url_for('create_match'))

        # Create new match
        new_match = Match(team_a=team_a, team_b=team_b, batsman=batsman)
        db.session.add(new_match)
        db.session.commit()

        flash(f'Match created! {batsman} vs {team_b} bowling', 'success')
        return redirect(url_for('wagon_wheel', match_id=new_match.id))

    return render_template('create.html')


@app.route('/match/<int:match_id>', methods=['GET'])
def wagon_wheel(match_id):
    """Wagon Wheel Page - Main visualization"""
    match = Match.query.get_or_404(match_id)
    stats = match.get_statistics()
    return render_template('wagon_wheel.html', match=match, stats=stats)


# ============================================================================
# API ENDPOINTS (AJAX)
# ============================================================================

@app.route('/api/match/<int:match_id>/add-shot', methods=['POST'])
def add_shot(match_id):
    """API: Add a shot to the wagon wheel"""
    match = Match.query.get_or_404(match_id)
    data = request.get_json()

    # Validation
    angle = data.get('angle')
    runs = data.get('runs')
    bowler = data.get('bowler', '')

    if angle is None or runs is None:
        return jsonify({'error': 'Missing required fields'}), 400

    try:
        angle = int(angle)
        runs = int(runs)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid angle or runs'}), 400

    if not (0 <= angle <= 360):
        return jsonify({'error': 'Angle must be between 0 and 360'}), 400

    if runs not in [0, 1, 2, 4, 6]:
        return jsonify({'error': 'Runs must be 0, 1, 2, 4, or 6'}), 400

    # Create shot
    shot = Shot(match_id=match_id, angle=angle, runs=runs, bowler=bowler)
    db.session.add(shot)
    db.session.commit()

    # Return updated stats
    stats = match.get_statistics()
    return jsonify({
        'success': True,
        'shot_id': shot.id,
        'shot_type': shot.get_shot_type(),
        'stats': stats
    })


@app.route('/api/match/<int:match_id>/shots', methods=['GET'])
def get_shots(match_id):
    """API: Get all shots for a match"""
    match = Match.query.get_or_404(match_id)
    shots_data = [{
        'id': shot.id,
        'angle': shot.angle,
        'runs': shot.runs,
        'bowler': shot.bowler,
        'type': shot.get_shot_type()
    } for shot in match.shots]

    return jsonify({
        'match_id': match_id,
        'shots': shots_data,
        'total': len(shots_data)
    })


@app.route('/api/match/<int:match_id>/delete-shot/<int:shot_id>', methods=['POST'])
def delete_shot(match_id, shot_id):
    """API: Delete a shot"""
    match = Match.query.get_or_404(match_id)
    shot = Shot.query.get_or_404(shot_id)

    if shot.match_id != match_id:
        return jsonify({'error': 'Shot not found in this match'}), 404

    db.session.delete(shot)
    db.session.commit()

    stats = match.get_statistics()
    return jsonify({'success': True, 'stats': stats})


@app.route('/api/match/<int:match_id>/complete', methods=['POST'])
def complete_match(match_id):
    """API: Mark match as completed"""
    match = Match.query.get_or_404(match_id)
    match.status = 'completed'
    db.session.commit()

    return jsonify({'success': True, 'status': 'completed'})


@app.route('/delete-match/<int:match_id>', methods=['POST'])
def delete_match(match_id):
    """Delete a match"""
    match = Match.query.get_or_404(match_id)
    db.session.delete(match)
    db.session.commit()
    flash('Match deleted successfully!', 'success')
    return redirect(url_for('home'))


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    db.session.rollback()
    return render_template('500.html'), 500


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
