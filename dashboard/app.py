from flask import Flask, render_template, jsonify
from datetime import datetime

app = Flask(__name__)

@app.route('/')
def home():

    return render_template('index.html')

@app.route('/api/status')

def get_status():
    
    status = {
        'bot_running': True,
        'current_time': datetime.now().stftime('%H:%M:%S'),
        'total_trades': 15,
        'total_pnl':45.50
                                               
    }
    return jsonify(status)

if __name__ == '__main__':
    print("🚀  strting Dashboard...")
    print("open:http://localhost5000")
    app.run(debug=True, port=5000)