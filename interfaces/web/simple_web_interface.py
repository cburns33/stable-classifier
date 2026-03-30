"""
Simple Web Interface for Stable Classifier
A lightweight web interface without complex dependencies.

Requirements:
    pip install flask

Usage:
    python simple_web_interface.py
"""

from flask import Flask, render_template_string, request, jsonify
import sys
import os
import threading
import webbrowser
from datetime import datetime

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from classifier import classify
    from utils import validate_address
    from cost_tracker import cost_tracker
except ImportError as e:
    print(f"Import error: {e}")
    print("Please make sure all required files are in the same directory.")
    sys.exit(1)

app = Flask(__name__)

# HTML template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🏢 Strip Center Classifier</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .header {
            text-align: center;
            color: #1f77b4;
            margin-bottom: 30px;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .input-group {
            margin-bottom: 20px;
        }
        input[type="text"] {
            width: 100%;
            padding: 12px;
            font-size: 16px;
            border: 2px solid #ddd;
            border-radius: 5px;
            box-sizing: border-box;
        }
        button {
            background-color: #1f77b4;
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            margin-right: 10px;
        }
        button:hover {
            background-color: #1665a0;
        }
        button:disabled {
            background-color: #ccc;
            cursor: not-allowed;
        }
        .result-box {
            background: #f0f8ff;
            padding: 20px;
            border-radius: 10px;
            border-left: 5px solid #1f77b4;
            margin-top: 20px;
        }
        .confidence-high { color: #2e8b57; font-weight: bold; }
        .confidence-medium { color: #ff8c00; font-weight: bold; }
        .confidence-low { color: #dc143c; font-weight: bold; }
        .strip-center { color: #2e8b57; }
        .not-strip-center { color: #dc143c; }
        .loading {
            display: none;
            text-align: center;
            margin: 20px 0;
        }
        .error {
            background: #ffe6e6;
            border-left: 5px solid #dc143c;
            padding: 15px;
            border-radius: 5px;
            margin-top: 20px;
        }
        .stats {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            margin-top: 20px;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🏢 Strip Center Classifier</h1>
        <p>Find out if a property address is a strip center (unanchored retail shopping center)</p>
    </div>
    
    <div class="container">
        <div class="input-group">
            <input type="text" id="address" placeholder="Enter property address (e.g., 123 Main St, Dallas, TX 75201)">
        </div>
        
        <button onclick="classifyAddress()" id="classifyBtn">🚀 Classify Address</button>
        <button onclick="clearResults()">🗑️ Clear</button>
        <button onclick="showCosts()">💰 Show Costs</button>
        
        <div class="loading" id="loading">
            <p>🔍 Analyzing address...</p>
        </div>
        
        <div id="results"></div>
    </div>
    
    <script>
        function classifyAddress() {
            const address = document.getElementById('address').value.trim();
            const btn = document.getElementById('classifyBtn');
            const loading = document.getElementById('loading');
            const results = document.getElementById('results');
            
            if (!address) {
                alert('Please enter an address to classify.');
                return;
            }
            
            btn.disabled = true;
            loading.style.display = 'block';
            results.innerHTML = '';
            
            fetch('/classify', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ address: address })
            })
            .then(response => response.json())
            .then(data => {
                loading.style.display = 'none';
                btn.disabled = false;
                displayResults(data, address);
            })
            .catch(error => {
                loading.style.display = 'none';
                btn.disabled = false;
                results.innerHTML = '<div class="error">❌ Classification failed: ' + error.message + '</div>';
            });
        }
        
        function displayResults(result, address) {
            const results = document.getElementById('results');
            let html = '<div class="result-box">';
            
            // Result
            if (result.is_strip_center === 'YES') {
                html += '<h2 class="strip-center">🏢 STRIP CENTER DETECTED</h2>';
                html += '<p>This property appears to be an unanchored strip center.</p>';
            } else if (result.is_strip_center === 'NO') {
                html += '<h2 class="not-strip-center">🚫 NOT A STRIP CENTER</h2>';
                html += '<p>This property does not appear to be a strip center.</p>';
            } else {
                html += '<h2>❓ UNCERTAIN</h2>';
                html += '<p>Could not determine classification.</p>';
            }
            
            // Confidence
            const confidence = result.confidence || 0;
            let confidenceClass = 'confidence-low';
            let confidenceText = 'Low Confidence';
            if (confidence >= 70) {
                confidenceClass = 'confidence-high';
                confidenceText = 'High Confidence';
            } else if (confidence >= 40) {
                confidenceClass = 'confidence-medium';
                confidenceText = 'Medium Confidence';
            }
            
            html += `<p><strong>Confidence Score:</strong> <span class="${confidenceClass}">${confidence}%</span> (${confidenceText})</p>`;
            
            // Anchored status
            if (result.anchored === 'YES') {
                html += '<p><strong>⚓ Anchored Center:</strong> Has anchor tenant (grocery/big-box)</p>';
            } else {
                html += '<p><strong>✅ Unanchored:</strong> No major anchor tenants detected</p>';
            }
            
            // Reasoning
            if (result.reasoning && result.reasoning.length > 0) {
                html += '<p><strong>Analysis Details:</strong></p><ul>';
                result.reasoning.forEach(reason => {
                    html += `<li>${reason}</li>`;
                });
                html += '</ul>';
            }
            
            // Place name
            if (result.raw && result.raw.place_name) {
                html += `<p><strong>Place Name:</strong> ${result.raw.place_name}</p>`;
            }
            
            // Tenants
            if (result.raw && result.raw.nearby_places && result.raw.nearby_places.length > 0) {
                html += '<p><strong>Nearby Businesses:</strong></p><ul>';
                result.raw.nearby_places.slice(0, 5).forEach(tenant => {
                    html += `<li>${tenant.name || 'Unknown'}</li>`;
                });
                html += '</ul>';
            }
            
            html += '</div>';
            results.innerHTML = html;
        }
        
        function clearResults() {
            document.getElementById('address').value = '';
            document.getElementById('results').innerHTML = '';
        }
        
        function showCosts() {
            fetch('/costs')
                .then(response => response.json())
                .then(data => {
                    const results = document.getElementById('results');
                    let html = '<div class="stats">';
                    html += '<h3>💰 Cost Information</h3>';
                    html += `<p><strong>Total Classifications:</strong> ${data.total_calls}</p>`;
                    html += `<p><strong>Free Calls Used:</strong> ${data.free_calls}</p>`;
                    html += `<p><strong>Paid Calls:</strong> ${data.paid_calls}</p>`;
                    html += `<p><strong>Today's Cost:</strong> $${data.total_cost.toFixed(3)}</p>`;
                    html += '<p><strong>💡 Cost Tips:</strong></p><ul>';
                    html += '<li>First 2,800 addresses/day are FREE</li>';
                    html += '<li>Typical cost: ~$0.086 per address</li>';
                    html += '<li>Use cost manager for detailed tracking</li>';
                    html += '</ul>';
                    html += '</div>';
                    results.innerHTML = html;
                })
                .catch(error => {
                    document.getElementById('results').innerHTML = 
                        '<div class="error">❌ Failed to load cost information</div>';
                });
        }
        
        // Allow Enter key to classify
        document.getElementById('address').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                classifyAddress();
            }
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/classify', methods=['POST'])
def classify():
    try:
        data = request.get_json()
        address = data.get('address', '').strip()
        
        if not address:
            return jsonify({'error': 'No address provided'}), 400
        
        # Validate address
        is_valid, issues = validate_address(address)
        if not is_valid:
            # Return validation warnings but still proceed
            pass
        
        # Classify
        result = classify(address)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/costs')
def costs():
    try:
        session_stats = cost_tracker.get_session_summary()
        return jsonify(session_stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def open_browser():
    """Open browser after a short delay"""
    import time
    time.sleep(1.5)
    webbrowser.open('http://127.0.0.1:5000')

if __name__ == '__main__':
    print("🌐 Starting Simple Web Interface...")
    print("📱 Open your browser and go to: http://127.0.0.1:5000")
    print("🛑 Press Ctrl+C to stop the server")
    
    # Open browser in a separate thread
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Run Flask app
    app.run(debug=False, host='127.0.0.1', port=5000, use_reloader=False)
