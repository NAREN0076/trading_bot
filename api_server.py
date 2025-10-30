"""
Flask API Server for Short Straddle Trading Bot
Provides REST endpoints for React dashboard
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import threading
import os
import sys
import json
from pathlib import Path

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from strategy import ShortStraddleStrategy

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Global bot instance
bot = None
bot_thread = None
bot_running = False


def get_bot_status():
    """Get current bot status and metrics"""
    if not bot:
        return {
            'running': False,
            'currentTime': datetime.now().strftime('%H:%M:%S'),
            'totalTrades': 0,
            'todayPnl': 0,
            'winRate': 0,
            'hasPosition': False
        }
    
    # Calculate stats from logs
    stats = calculate_stats_from_logs()
    
    return {
        'running': bot_running,
        'currentTime': datetime.now().strftime('%H:%M:%S'),
        'totalTrades': stats['total_trades'],
        'todayPnl': stats['today_pnl'],
        'winRate': stats['win_rate'],
        'hasPosition': bool(bot.call_position or bot.put_position)
    }


def get_current_position():
    """Get current position details"""
    if not bot or (not bot.call_position and not bot.put_position):
        return None
    
    try:
        # Get current prices
        call_current = None
        put_current = None
        call_pnl = 0
        put_pnl = 0
        call_pnl_pct = 0
        put_pnl_pct = 0
        
        if bot.call_position and bot.call_entry_price:
            call_current = bot.get_option_price(bot.call_position['id'])
            if call_current:
                call_pnl = bot.call_entry_price - call_current
                call_pnl_pct = (call_pnl / bot.call_entry_price) * 100
        
        if bot.put_position and bot.put_entry_price:
            put_current = bot.get_option_price(bot.put_position['id'])
            if put_current:
                put_pnl = bot.put_entry_price - put_current
                put_pnl_pct = (put_pnl / bot.put_entry_price) * 100
        
        total_pnl = call_pnl + put_pnl
        
        # Get strike price
        strike = None
        if bot.call_position:
            strike = bot.call_position.get('strike_price')
        elif bot.put_position:
            strike = bot.put_position.get('strike_price')
        
        # Calculate time to expiry
        time_to_expiry = "N/A"
        if bot.call_position:
            settlement = bot.call_position.get('settlement_time')
            if settlement:
                try:
                    settlement_dt = datetime.fromisoformat(settlement.replace('Z', '+00:00'))
                    now = datetime.now(settlement_dt.tzinfo)
                    delta = settlement_dt - now
                    hours = int(delta.total_seconds() // 3600)
                    minutes = int((delta.total_seconds() % 3600) // 60)
                    time_to_expiry = f"{hours}h {minutes}m"
                except:
                    pass
        
        return {
            'strike': strike or 0,
            'callEntry': bot.call_entry_price or 0,
            'callCurrent': call_current or 0,
            'callPnl': call_pnl_pct,
            'callSlPrice': bot.call_sl_price or 0,
            'putEntry': bot.put_entry_price or 0,
            'putCurrent': put_current or 0,
            'putPnl': put_pnl_pct,
            'putSlPrice': bot.put_sl_price or 0,
            'totalPnl': total_pnl,
            'timeToExpiry': time_to_expiry,
            'oneLegHitSl': bot.one_leg_hit_sl
        }
    
    except Exception as e:
        print(f"Error getting position: {e}")
        return None


def calculate_stats_from_logs():
    """Calculate trading statistics from log files"""
    stats = {
        'total_trades': 0,
        'today_pnl': 0,
        'win_rate': 0,
        'wins': 0,
        'losses': 0
    }
    
    try:
        log_dir = 'logs'
        if not os.path.exists(log_dir):
            return stats
        
        today = datetime.now().strftime('%Y%m%d')
        log_file = os.path.join(log_dir, f"strategy_{today}.log")
        
        if os.path.exists(log_file):
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
                # Count trades (SHORT STRADDLE OPENED)
                stats['total_trades'] = content.count('SHORT STRADDLE OPENED')
                
                # Count stop losses
                call_sl_count = content.count('CALL STOP LOSS TRIGGERED')
                put_sl_count = content.count('PUT STOP LOSS TRIGGERED')
                stats['losses'] = call_sl_count + put_sl_count
                
                # Extract P&L values (simplified)
                # In a real implementation, parse the actual P&L values
                if stats['total_trades'] > 0:
                    stats['wins'] = stats['total_trades'] - stats['losses']
                    if stats['total_trades'] > 0:
                        stats['win_rate'] = round((stats['wins'] / stats['total_trades']) * 100, 1)
    
    except Exception as e:
        print(f"Error calculating stats: {e}")
    
    return stats


def get_recent_logs(lines=20):
    """Get recent log entries"""
    try:
        log_dir = 'logs'
        if not os.path.exists(log_dir):
            return []
        
        today = datetime.now().strftime('%Y%m%d')
        log_file = os.path.join(log_dir, f"strategy_{today}.log")
        
        if not os.path.exists(log_file):
            return []
        
        with open(log_file, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
            recent = all_lines[-lines:] if len(all_lines) > lines else all_lines
            
            # Format logs for frontend
            formatted_logs = []
            for line in recent:
                line = line.strip()
                if line:
                    # Extract timestamp and message
                    if '[' in line and ']' in line:
                        parts = line.split(']', 2)
                        if len(parts) >= 3:
                            timestamp = parts[0].replace('[', '').strip()
                            level = parts[1].replace('[', '').strip()
                            message = parts[2].strip()
                            
                            # Determine log type
                            log_type = 'info'
                            if 'ERROR' in level or '✗' in message:
                                log_type = 'error'
                            elif 'WARNING' in level or '⚠' in message:
                                log_type = 'warning'
                            elif '✓' in message or 'SUCCESS' in message:
                                log_type = 'success'
                            
                            formatted_logs.append({
                                'timestamp': timestamp.split(' ')[1] if ' ' in timestamp else timestamp,
                                'message': message,
                                'type': log_type
                            })
            
            return formatted_logs
    
    except Exception as e:
        print(f"Error reading logs: {e}")
        return []


def run_bot_loop():
    """Run bot in background thread"""
    global bot_running
    try:
        bot.run()
    except Exception as e:
        print(f"Bot error: {e}")
        bot_running = False


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/api/dashboard', methods=['GET'])
def get_dashboard_data():
    """Get all dashboard data in one call"""
    return jsonify({
        'status': get_bot_status(),
        'position': get_current_position(),
        'logs': get_recent_logs(30)
    })


@app.route('/api/status', methods=['GET'])
def get_status():
    """Get bot status only"""
    return jsonify(get_bot_status())


@app.route('/api/position', methods=['GET'])
def get_position():
    """Get current position only"""
    position = get_current_position()
    return jsonify(position if position else {})


@app.route('/api/logs', methods=['GET'])
def get_logs():
    """Get recent logs"""
    lines = request.args.get('lines', 50, type=int)
    return jsonify(get_recent_logs(lines))


@app.route('/api/bot/start', methods=['POST'])
def start_bot():
    """Start the trading bot"""
    global bot, bot_thread, bot_running
    
    try:
        if bot_running:
            return jsonify({'success': False, 'message': 'Bot is already running'}), 400
        
        # Initialize bot
        if not bot:
            bot = ShortStraddleStrategy()
        
        # Start bot in background thread
        bot_running = True
        bot_thread = threading.Thread(target=run_bot_loop, daemon=True)
        bot_thread.start()
        
        return jsonify({
            'success': True,
            'message': 'Bot started successfully'
        })
    
    except Exception as e:
        bot_running = False
        return jsonify({
            'success': False,
            'message': f'Failed to start bot: {str(e)}'
        }), 500


@app.route('/api/bot/stop', methods=['POST'])
def stop_bot():
    """Stop the trading bot"""
    global bot_running
    
    try:
        bot_running = False
        
        return jsonify({
            'success': True,
            'message': 'Bot stopped successfully'
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to stop bot: {str(e)}'
        }), 500


@app.route('/api/bot/force-close', methods=['POST'])
def force_close_positions():
    """Force close all positions"""
    global bot
    
    try:
        if not bot:
            return jsonify({'success': False, 'message': 'Bot not initialized'}), 400
        
        closed_positions = []
        
        # Close call position
        if bot.call_position:
            result = bot.place_close_order(bot.call_position['id'], size=1)
            if result:
                closed_positions.append('Call')
                bot.call_position = None
        
        # Close put position
        if bot.put_position:
            result = bot.place_close_order(bot.put_position['id'], size=1)
            if result:
                closed_positions.append('Put')
                bot.put_position = None
        
        # Clear position data
        bot.clear_positions()
        
        if closed_positions:
            return jsonify({
                'success': True,
                'message': f'Closed positions: {", ".join(closed_positions)}'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'No positions to close'
            }), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to close positions: {str(e)}'
        }), 500


@app.route('/api/bot/execute-entry', methods=['POST'])
def execute_manual_entry():
    """Manually execute entry (for testing)"""
    global bot
    
    try:
        if not bot:
            bot = ShortStraddleStrategy()
        
        data = request.get_json() or {}
        position_size = data.get('position_size', 1)
        
        success = bot.execute_entry(position_size=position_size)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Entry executed successfully',
                'position': get_current_position()
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to execute entry'
            }), 500
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error executing entry: {str(e)}'
        }), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║         SHORT STRADDLE BOT - API SERVER                 ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    
    API Endpoints:
    ─────────────────────────────────────────────────────────
    GET  /api/dashboard          - Get all dashboard data
    GET  /api/status             - Get bot status
    GET  /api/position           - Get current position
    GET  /api/logs               - Get recent logs
    POST /api/bot/start          - Start the bot
    POST /api/bot/stop           - Stop the bot
    POST /api/bot/force-close    - Force close all positions
    POST /api/bot/execute-entry  - Manual entry (testing)
    GET  /api/health             - Health check
    ─────────────────────────────────────────────────────────
    
    Server running on: http://localhost:5000
    React dashboard:   http://localhost:3000
    
    Press Ctrl+C to stop the server
    """)
    
    # Initialize bot instance
    try:
        bot = ShortStraddleStrategy()
        print("\n✓ Bot initialized successfully\n")
    except Exception as e:
        print(f"\n✗ Error initializing bot: {e}")
        print("Bot will be initialized when started via API\n")
    
    # Run Flask server
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)