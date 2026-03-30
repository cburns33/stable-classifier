"""
Simple Web Interface for Stable Classifier
A user-friendly web interface for non-technical users.

Requirements:
    pip install streamlit

Usage:
    streamlit run web_interface.py
"""

import streamlit as st
import pandas as pd
import sys
import os
from io import StringIO

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from classifier import classify
    from utils import validate_address
    from cost_tracker import cost_tracker, show_cost_info
except ImportError as e:
    st.error(f"Import error: {e}")
    st.error("Please make sure all required files are in the same directory.")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="Strip Center Classifier",
    page_icon="🏢",
    layout="centered",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .result-box {
        background: #f0f8ff;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
        margin: 1rem 0;
    }
    .confidence-high {
        color: #2e8b57;
        font-weight: bold;
    }
    .confidence-medium {
        color: #ff8c00;
        font-weight: bold;
    }
    .confidence-low {
        color: #dc143c;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-header">🏢 Strip Center Classifier</h1>', unsafe_allow_html=True)
st.markdown("""
**Find out if a property address is a strip center (unanchored retail shopping center).**
Enter an address below to get instant classification with confidence scoring.
""")

# Sidebar with cost info and settings
with st.sidebar:
    st.header("💰 Cost Information")
    
    # Show current costs
    if st.button("Show Current Costs"):
        with st.spinner("Loading cost information..."):
            # Capture cost tracker output
            old_stdout = sys.stdout
            sys.stdout = StringIO()
            try:
                show_cost_info()
                cost_output = sys.stdout.getvalue()
            finally:
                sys.stdout = old_stdout
            
            st.text(cost_output)
    
    st.markdown("---")
    st.markdown("**💡 Cost Tips:**")
    st.markdown("- First 2,800 addresses/day are FREE")
    st.markdown("- Typical cost: ~$0.086 per address")
    st.markdown("- Set budget limits to control spending")

# Main interface
col1, col2 = st.columns([2, 1])

with col1:
    st.header("🔍 Classify an Address")
    
    # Address input
    address = st.text_input(
        "Enter Property Address:",
        placeholder="e.g., 123 Main St, Dallas, TX 75201",
        help="Enter a complete address including city and state for best results"
    )
    
    # Classification button
    if st.button("🚀 Classify Address", type="primary", use_container_width=True):
        if not address:
            st.error("Please enter an address to classify.")
        else:
            # Validate address
            is_valid, issues = validate_address(address)
            if not is_valid:
                st.warning("⚠️ Address Issues Detected:")
                for issue in issues:
                    st.warning(f"• {issue}")
                st.info("You can still proceed, but results may be less accurate.")
            
            # Show progress
            with st.spinner("🔍 Analyzing address..."):
                try:
                    result = classify(address)
                    
                    # Display results
                    st.markdown('<div class="result-box">', unsafe_allow_html=True)
                    
                    # Result indicator
                    if result.get("is_strip_center") == "YES":
                        st.success("🏢 **STRIP CENTER DETECTED**")
                        st.info("This property appears to be an unanchored strip center.")
                    elif result.get("is_strip_center") == "NO":
                        st.error("🚫 **NOT A STRIP CENTER**")
                        st.info("This property does not appear to be a strip center.")
                    else:
                        st.warning("❓ **UNCERTAIN**")
                        st.info("Could not determine classification.")
                    
                    # Confidence score
                    confidence = result.get("confidence", 0)
                    if confidence >= 70:
                        confidence_class = "confidence-high"
                        confidence_text = "High Confidence"
                    elif confidence >= 40:
                        confidence_class = "confidence-medium"
                        confidence_text = "Medium Confidence"
                    else:
                        confidence_class = "confidence-low"
                        confidence_text = "Low Confidence"
                    
                    st.markdown(f"""
                    **Confidence Score:** <span class="{confidence_class}">{confidence}%</span> ({confidence_text})
                    """, unsafe_allow_html=True)
                    
                    # Anchored status
                    anchored = result.get("anchored", "NO")
                    if anchored == "YES":
                        st.warning(f"⚓ **Anchored Center**: Has anchor tenant (grocery/big-box)")
                    else:
                        st.success("✅ **Unanchored**: No major anchor tenants detected")
                    
                    # Reasoning
                    if result.get("reasoning"):
                        st.markdown("**Analysis Details:**")
                        for reason in result.get("reasoning", []):
                            st.write(f"• {reason}")
                    
                    # Place name
                    if result.get("raw", {}).get("place_name"):
                        st.markdown(f"**Place Name:** {result['raw']['place_name']}")
                    
                    # Tenant info
                    if result.get("raw", {}).get("nearby_places"):
                        tenants = result["raw"]["nearby_places"][:5]  # Show first 5
                        if tenants:
                            st.markdown("**Nearby Businesses:**")
                            for tenant in tenants:
                                st.write(f"• {tenant.get('name', 'Unknown')}")
                    
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                except Exception as e:
                    st.error(f"❌ Classification failed: {e}")
                    st.info("Please check the address and try again.")

with col2:
    st.header("📊 Quick Stats")
    
    # Show session statistics
    session_stats = cost_tracker.get_session_summary()
    
    st.metric("Classifications Today", session_stats["total_calls"])
    st.metric("Free Calls Used", session_stats["free_calls"])
    st.metric("Paid Calls", session_stats["paid_calls"])
    st.metric("Today's Cost", f"${session_stats['total_cost']:.3f}")
    
    st.markdown("---")
    st.header("📋 How It Works")
    
    st.markdown("""
    **1. Address Analysis**
    - Validates address format
    - Geocodes to coordinates
    
    **2. Place Detection**
    - Searches Google Places API
    - Analyzes nearby businesses
    
    **3. Smart Scoring**
    - Evaluates tenant mix
    - Checks for anchor stores
    - Applies strip center rules
    
    **4. Results**
    - Confidence score (0-100%)
    - Detailed reasoning
    - Tenant information
    """)

# Batch processing section
st.markdown("---")
st.header("📁 Batch Processing")

col_batch1, col_batch2 = st.columns([2, 1])

with col_batch1:
    st.markdown("**Upload CSV File for Batch Classification**")
    
    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=['csv'],
        help="CSV should have an 'address' column with property addresses"
    )
    
    if uploaded_file is not None:
        try:
            # Read CSV
            df = pd.read_csv(uploaded_file)
            
            # Show preview
            st.subheader("📋 File Preview")
            st.dataframe(df.head())
            
            # Check for address column
            if 'address' not in df.columns:
                st.error("❌ CSV must have an 'address' column")
            else:
                st.info(f"✅ Found {len(df)} addresses to classify")
                
                # Cost estimate
                st.info(f"💰 Estimated cost: ${len(df) * 0.086:.2f} (may be less with free quotas)")
                
                if st.button("🚀 Start Batch Classification", type="primary"):
                    st.info("Batch processing would start here...")
                    st.info("(This is a demo - full batch processing requires the command-line version)")
        
        except Exception as e:
            st.error(f"❌ Error reading file: {e}")

with col_batch2:
    st.markdown("**CSV Format Requirements:**")
    st.code("""
address,name,metro
123 Main St, Dallas, TX,Property A,Dallas
456 Oak Ave, Chicago, IL,Property B,Chicago
    """)
    
    st.markdown("**Required:** `address` column")
    st.markdown("**Optional:** `name`, `metro` columns")
    
    st.markdown("---")
    st.markdown("**💡 For large batches,** use the command-line version:")
    st.code("python classifier.py --batch")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>🏢 Strip Center Classifier - Real Estate Analysis Tool</p>
    <p>Need help? Check the README.md file or run <code>python setup_wizard.py</code></p>
</div>
""", unsafe_allow_html=True)
