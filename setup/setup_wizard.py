"""
Configuration Wizard for Stable Classifier
Guides users through initial setup and configuration.

Usage:
    python setup_wizard.py
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional

# Import our modules
from config import config
from utils import setup_logging, validate_api_key


class SetupWizard:
    """Guides users through initial setup."""
    
    def __init__(self):
        self.logger = setup_logging(verbose=False)
        self.config_data = {}
    
    def print_header(self):
        """Print welcome header."""
        print("=" * 70)
        print("🏢 STABLE CLASSIFIER SETUP WIZARD")
        print("=" * 70)
        print("This wizard will help you configure the stable classifier system.")
        print("You'll need a Google Places API key to use the classification features.")
        print()
    
    def check_existing_setup(self) -> bool:
        """Check if system is already configured."""
        env_file = Path(".env")
        
        if env_file.exists():
            print("📁 Found existing .env file")
            
            # Check for API key
            with open(env_file, 'r') as f:
                content = f.read()
                if "GOOGLE_PLACES_API_KEY=" in content:
                    api_key = os.getenv("GOOGLE_PLACES_API_KEY", "")
                    is_valid, issues = validate_api_key(api_key)
                    
                    if is_valid and api_key and api_key not in ["your_api_key_here", ""]:
                        print("✅ Valid API key found")
                        response = input("Do you want to reconfigure anyway? (y/N): ").strip().lower()
                        return response in ['y', 'yes']
                    else:
                        print("⚠️ API key found but may be invalid")
                        return True
                else:
                    print("⚠️ No API key found in .env file")
                    return True
        
        return True
    
    def get_api_key(self) -> str:
        """Get Google Places API key from user."""
        print("\n" + "=" * 50)
        print("🔑 GOOGLE PLACES API KEY SETUP")
        print("=" * 50)
        
        print("To classify addresses, you need a Google Places API key.")
        print()
        print("Steps to get your API key:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Sign in with your Google account")
        print("3. Create a new project or select an existing one")
        print("4. In the navigation menu, go to APIs & Services > Library")
        print("5. Search for 'Places API' and click Enable")
        print("6. Go to APIs & Services > Credentials")
        print("7. Click 'Create Credentials' > 'API key'")
        print("8. Copy the API key (it looks like: AIzaSy...)")
        print()
        print("💡 Tip: Google provides $200/month free credit, which is plenty for testing!")
        print()
        
        while True:
            api_key = input("Enter your Google Places API key: ").strip()
            
            if not api_key:
                response = input("No API key entered. Skip for now? (y/N): ").strip().lower()
                if response in ['y', 'yes']:
                    return ""
                continue
            
            # Validate API key format
            is_valid, issues = validate_api_key(api_key)
            
            if is_valid:
                print("✅ API key format looks valid!")
                return api_key
            else:
                print("⚠️ API key validation issues:")
                for issue in issues:
                    print(f"   - {issue}")
                
                response = input("Try again? (Y/n): ").strip().lower()
                if response in ['n', 'no']:
                    return ""
    
    def create_env_file(self, api_key: str):
        """Create or update .env file."""
        env_file = Path(".env")
        
        if env_file.exists():
            # Backup existing file
            backup_file = Path(".env.backup")
            if not backup_file.exists():
                env_file.rename(backup_file)
                print(f"📁 Backed up existing .env to .env.backup")
            else:
                print(f"📁 Existing backup found, overwriting .env")
        
        # Create new .env file
        with open(env_file, 'w') as f:
            f.write(f"GOOGLE_PLACES_API_KEY={api_key}\n")
        
        print(f"✅ Created .env file with API key")
    
    def configure_settings(self):
        """Configure additional settings."""
        print("\n" + "=" * 50)
        print("⚙️ ADDITIONAL SETTINGS")
        print("=" * 50)
        
        print("Let's configure some optional settings (press Enter to use defaults):")
        print()
        
        # Max workers for batch processing
        default_workers = config.classification.max_workers
        workers_input = input(f"Max workers for batch processing (default: {default_workers}): ").strip()
        if workers_input:
            try:
                workers = int(workers_input)
                if 1 <= workers <= 20:
                    self.config_data["MAX_WORKERS"] = str(workers)
                else:
                    print("⚠️ Workers must be between 1 and 20, using default")
            except ValueError:
                print("⚠️ Invalid number, using default")
        
        # Request timeout
        default_timeout = config.api.request_timeout
        timeout_input = input(f"API request timeout in seconds (default: {default_timeout}): ").strip()
        if timeout_input:
            try:
                timeout = int(timeout_input)
                if 5 <= timeout <= 120:
                    self.config_data["REQUEST_TIMEOUT"] = str(timeout)
                else:
                    print("⚠️ Timeout must be between 5 and 120 seconds, using default")
            except ValueError:
                print("⚠️ Invalid number, using default")
        
        # Verbose logging preference
        verbose_input = input("Enable verbose logging by default? (y/N): ").strip().lower()
        if verbose_input in ['y', 'yes']:
            self.config_data["VERBOSE_DEFAULT"] = "true"
    
    def update_env_file(self):
        """Update .env file with additional settings."""
        if not self.config_data:
            return
        
        env_file = Path(".env")
        
        with open(env_file, 'a') as f:
            f.write("\n# Additional settings\n")
            for key, value in self.config_data.items():
                f.write(f"{key}={value}\n")
        
        print("✅ Added additional settings to .env file")
    
    def test_configuration(self):
        """Test the configuration."""
        print("\n" + "=" * 50)
        print("🧪 TESTING CONFIGURATION")
        print("=" * 50)
        
        # Reload environment variables
        from dotenv import load_dotenv
        load_dotenv()
        
        # Test API key
        api_key = os.getenv("GOOGLE_PLACES_API_KEY", "")
        if not api_key:
            print("⚠️ No API key configured - classification features won't work")
            return False
        
        is_valid, issues = validate_api_key(api_key)
        if not is_valid:
            print("❌ API key validation failed:")
            for issue in issues:
                print(f"   - {issue}")
            return False
        
        print("✅ API key format is valid")
        
        # Test a simple classification (this will fail with placeholder key but shows the process)
        print("🔍 Testing classification with sample address...")
        try:
            from classifier import classify
            result = classify("123 Main St, Test City, TS")
            
            if result.get("is_strip_center") is None:
                print("⚠️ Classification returned no result (likely due to API restrictions)")
                print("   This is normal if you're using a test/placeholder API key")
            else:
                print("✅ Classification test successful")
                
        except Exception as e:
            print(f"⚠️ Classification test failed: {e}")
            print("   This might be due to API restrictions or network issues")
        
        return True
    
    def show_next_steps(self):
        """Show what to do next."""
        print("\n" + "=" * 50)
        print("🎉 SETUP COMPLETE!")
        print("=" * 50)
        
        print("Your stable classifier is now configured. Here's what you can do:")
        print()
        
        print("📊 Classify addresses:")
        print("   python classifier.py \"123 Main St, Dallas, TX\"")
        print("   python classifier.py --batch")
        print()
        
        print("🔍 Analyze results:")
        print("   python analyze_results.py results.csv")
        print()
        
        print("🧹 Manage data:")
        print("   python data_manager.py validate addresses.csv")
        print("   python data_manager.py deduplicate file1.csv file2.csv")
        print()
        
        print("💬 Interactive mode:")
        print("   python interactive_classifier.py")
        print()
        
        print("📚 Get help:")
        print("   python classifier.py --help")
        print("   python analyze_results.py --help")
        print()
        
        print("📖 Read the README.md file for detailed documentation")
        print()
        
        print("Happy classifying! 🏢")
    
    def run(self):
        """Run the setup wizard."""
        self.print_header()
        
        # Check if setup is already done
        if not self.check_existing_setup():
            print("✅ Setup already complete!")
            self.show_next_steps()
            return
        
        # Get API key
        api_key = self.get_api_key()
        
        # Create .env file
        self.create_env_file(api_key)
        
        # Configure additional settings
        self.configure_settings()
        
        # Update .env file with additional settings
        if self.config_data:
            self.update_env_file()
        
        # Test configuration
        self.test_configuration()
        
        # Show next steps
        self.show_next_steps()


def main():
    """Main entry point."""
    try:
        wizard = SetupWizard()
        wizard.run()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
