"""
Interactive Strip Center Classifier
Provides an interactive command-line interface for classifying addresses.

Usage:
    python interactive_classifier.py
    python interactive_classifier.py --batch-mode
"""

import os
import sys
import json
import argparse
from typing import List, Dict, Any

# Import our modules
from classifier import classify, print_result
from utils import setup_logging, validate_address, validate_api_key
from config import config


class InteractiveClassifier:
    """Interactive classifier interface."""
    
    def __init__(self, verbose: bool = False):
        self.logger = setup_logging(verbose)
        self.history: List[Dict[str, Any]] = []
        self.session_stats = {
            "total_classified": 0,
            "strip_centers": 0,
            "non_strip_centers": 0,
            "errors": 0,
            "avg_confidence": 0.0
        }
    
    def check_setup(self) -> bool:
        """Check if the system is properly configured."""
        self.logger.info("Checking system configuration...")
        
        # Check API key
        api_key = os.getenv("GOOGLE_PLACES_API_KEY", "")
        is_valid, issues = validate_api_key(api_key)
        
        if not is_valid:
            self.logger.error("❌ Google Places API key issues:")
            for issue in issues:
                self.logger.error(f"   - {issue}")
            self.logger.info("\\nTo get an API key:")
            self.logger.info("1. Go to https://console.cloud.google.com/")
            self.logger.info("2. Create a new project or select existing one")
            self.logger.info("3. Enable the 'Places API'") 
            self.logger.info("4. Create credentials -> API key")
            self.logger.info("5. Add the key to your .env file: GOOGLE_PLACES_API_KEY=your_key_here")
            return False
        
        self.logger.info("✅ API key format is valid")
        return True
    
    def classify_address(self, address: str) -> Dict[str, Any]:
        """Classify a single address and update statistics."""
        try:
            result = classify(address)
            
            # Update history
            result["timestamp"] = self._get_timestamp()
            self.history.append(result)
            
            # Update statistics
            self.session_stats["total_classified"] += 1
            
            if result["is_strip_center"] == "YES":
                self.session_stats["strip_centers"] += 1
            elif result["is_strip_center"] == "NO":
                self.session_stats["non_strip_centers"] += 1
            else:
                self.session_stats["errors"] += 1
            
            # Update average confidence
            confidences = [r["confidence"] for r in self.history if r["confidence"] > 0]
            if confidences:
                self.session_stats["avg_confidence"] = sum(confidences) / len(confidences)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Classification failed: {e}")
            error_result = {
                "address": address,
                "is_strip_center": "ERROR",
                "confidence": 0,
                "reasoning": [f"Classification error: {e}"],
                "raw": {}
            }
            self.history.append(error_result)
            self.session_stats["errors"] += 1
            return error_result
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def show_help(self):
        """Show help information."""
        print("\\n" + "="*60)
        print("INTERACTIVE STRIP CENTER CLASSIFIER")
        print("="*60)
        print("\\nCommands:")
        print("  address <address>    - Classify a specific address")
        print("  stats                - Show session statistics")
        print("  history [n]          - Show last n classifications (default: 5)")
        print("  export <filename>    - Export history to JSON file")
        print("  clear                - Clear session history")
        print("  help                 - Show this help")
        print("  quit/exit            - Exit the program")
        print("\\nExamples:")
        print("  address 123 Main St, Dallas, TX")
        print("  address 456 Oak Ave, Chicago, IL")
        print("  history 10")
        print("  export my_results.json")
        print("\\nTips:")
        print("  - Use full addresses with city, state for best results")
        print("  - The system will validate addresses before classification")
        print("  - Results include confidence scores and detailed reasoning")
        print("="*60)
    
    def show_stats(self):
        """Show session statistics."""
        print("\\n" + "="*50)
        print("SESSION STATISTICS")
        print("="*50)
        
        stats = self.session_stats
        total = stats["total_classified"]
        
        if total == 0:
            print("No addresses classified yet.")
            return
        
        print(f"Total classified: {total}")
        print(f"Strip centers: {stats['strip_centers']} ({stats['strip_centers']/total*100:.1f}%)")
        print(f"Non-strip centers: {stats['non_strip_centers']} ({stats['non_strip_centers']/total*100:.1f}%)")
        print(f"Errors: {stats['errors']} ({stats['errors']/total*100:.1f}%)")
        print(f"Average confidence: {stats['avg_confidence']:.1f}%")
        
        # Show strip center percentage
        if stats["strip_centers"] + stats["non_strip_centers"] > 0:
            strip_pct = stats["strip_centers"] / (stats["strip_centers"] + stats["non_strip_centers"]) * 100
            print(f"Strip center rate (excluding errors): {strip_pct:.1f}%")
    
    def show_history(self, count: int = 5):
        """Show classification history."""
        if not self.history:
            print("No classification history yet.")
            return
        
        print(f"\\nLast {min(count, len(self.history))} classifications:")
        print("-" * 60)
        
        for record in self.history[-count:]:
            print(f"📍 {record['address']}")
            print(f"   Result: {record.get('is_strip_center', 'UNKNOWN')} (Confidence: {record.get('confidence', 0)}%)")
            if record.get('timestamp'):
                print(f"   Time: {record['timestamp']}")
            print()
    
    def export_history(self, filename: str):
        """Export classification history to JSON file."""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump({
                    "session_stats": self.session_stats,
                    "history": self.history,
                    "export_timestamp": self._get_timestamp()
                }, f, indent=2)
            
            print(f"Exported {len(self.history)} records to {filename}")
            
        except Exception as e:
            print(f"Export failed: {e}")
    
    def clear_history(self):
        """Clear session history and reset statistics."""
        self.history.clear()
        self.session_stats = {
            "total_classified": 0,
            "strip_centers": 0,
            "non_strip_centers": 0,
            "errors": 0,
            "avg_confidence": 0.0
        }
        print("Session history cleared.")
    
    def run_interactive(self):
        """Run the interactive session."""
        print("\\n🏢 Welcome to the Interactive Strip Center Classifier!")
        print("Type 'help' for commands or 'quit' to exit.")
        
        while True:
            try:
                user_input = input("\\n> ").strip()
                
                if not user_input:
                    continue
                
                # Parse command
                parts = user_input.split(maxsplit=1)
                command = parts[0].lower()
                args = parts[1] if len(parts) > 1 else ""
                
                if command in ['quit', 'exit', 'q']:
                    print("Goodbye! 👋")
                    break
                
                elif command == 'help':
                    self.show_help()
                
                elif command == 'address':
                    if not args:
                        print("Please provide an address: address <address>")
                        continue
                    
                    # Validate address format first
                    is_valid, issues = validate_address(args)
                    if not is_valid:
                        print(f"⚠️ Address validation issues:")
                        for issue in issues:
                            print(f"   - {issue}")
                        response = input("Continue anyway? (y/N): ").strip().lower()
                        if response not in ['y', 'yes']:
                            continue
                    
                    print(f"\\n🔍 Classifying: {args}")
                    print("-" * 40)
                    
                    result = self.classify_address(args)
                    print_result(result)
                
                elif command == 'stats':
                    self.show_stats()
                
                elif command == 'history':
                    try:
                        count = int(args) if args else 5
                        self.show_history(count)
                    except ValueError:
                        print("Please provide a valid number: history [count]")
                
                elif command == 'export':
                    if not args:
                        print("Please provide a filename: export <filename>")
                        continue
                    
                    self.export_history(args)
                
                elif command == 'clear':
                    response = input("Clear all session history? (y/N): ").strip().lower()
                    if response in ['y', 'yes']:
                        self.clear_history()
                
                else:
                    print(f"Unknown command: {command}")
                    print("Type 'help' for available commands.")
            
            except KeyboardInterrupt:
                print("\\n\\nGoodbye! 👋")
                break
            except Exception as e:
                print(f"Error: {e}")
    
    def run_batch_mode(self):
        """Run in batch mode with predefined addresses."""
        print("🏢 Batch Mode - Strip Center Classifier")
        print("Enter addresses one by one (press Enter with empty line to finish):")
        
        addresses = []
        while True:
            address = input(f"Address {len(addresses) + 1}: ").strip()
            if not address:
                break
            addresses.append(address)
        
        if not addresses:
            print("No addresses provided.")
            return
        
        print(f"\\nClassifying {len(addresses)} addresses...")
        print("=" * 50)
        
        for i, address in enumerate(addresses, 1):
            print(f"\\n[{i}/{len(addresses)}] {address}")
            print("-" * 30)
            
            result = self.classify_address(address)
            print_result(result)
        
        # Show final statistics
        self.show_stats()


def main():
    parser = argparse.ArgumentParser(
        description="Interactive strip center classifier."
    )
    parser.add_argument(
        "--batch-mode", action="store_true",
        help="Run in batch mode (enter multiple addresses at once)"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Enable verbose logging"
    )
    args = parser.parse_args()
    
    # Set up logging
    logger = setup_logging(args.verbose)
    
    # Create interactive classifier
    classifier = InteractiveClassifier(verbose=args.verbose)
    
    # Check system setup
    if not classifier.check_setup():
        print("\\n⚠️ System setup incomplete. Some features may not work properly.")
        response = input("Continue anyway? (y/N): ").strip().lower()
        if response not in ['y', 'yes']:
            sys.exit(1)
    
    try:
        if args.batch_mode:
            classifier.run_batch_mode()
        else:
            classifier.run_interactive()
    except KeyboardInterrupt:
        print("\\n\\nGoodbye! 👋")
    except Exception as e:
        logger.error(f"Session failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
