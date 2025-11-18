#!/usr/bin/env python3
"""
SSH Tunnel Manager for Database Connection

This script establishes an SSH tunnel to forward a local port to a remote database.
Can be run standalone or imported as a module.

Usage:
    python ssh_tunnel.py
"""

from sshtunnel import SSHTunnelForwarder
import time
import signal
import sys
from pathlib import Path

# Import settings from config
try:
    from app.config import settings

    SSH_HOST = settings.ssh_host
    SSH_PORT = settings.ssh_port
    SSH_USERNAME = settings.db_user
    SSH_PASSWORD = settings.db_pswd
    SSH_KEY_PATH = settings.db_ssh_key

    DB_HOST = settings.db_host
    DB_PORT = int(settings.db_port)
except ImportError:
    print("Warning: Could not import settings from config module")
    print("Please ensure config.py exists with proper settings")
    sys.exit(1)


class SSHTunnelManager:
    """Manages SSH tunnel connection to remote database"""

    def __init__(self):
        self.tunnel = None
        self.local_bind_port = None

    def start(self):
        """Start the SSH tunnel"""
        try:
            # Prepare SSH authentication
            ssh_auth = {
                'ssh_address_or_host': (SSH_HOST, SSH_PORT),
                'ssh_username': SSH_USERNAME,
                'remote_bind_address': (DB_HOST, DB_PORT),
                'local_bind_address': ('127.0.0.1', 0),  # 0 = use any available port
            }

            # Add authentication method (password or key)
            if SSH_KEY_PATH and Path(SSH_KEY_PATH).exists():
                ssh_auth['ssh_pkey'] = SSH_KEY_PATH
                if SSH_PASSWORD:
                    ssh_auth['ssh_private_key_password'] = SSH_PASSWORD
                print(f"Using SSH key: {SSH_KEY_PATH}")
            else:
                ssh_auth['ssh_password'] = SSH_PASSWORD
                print("Using SSH password authentication")

            # Create and start tunnel
            self.tunnel = SSHTunnelForwarder(**ssh_auth)
            self.tunnel.start()

            self.local_bind_port = self.tunnel.local_bind_port

            print(f"\n{'='*60}")
            print(f"SSH Tunnel established successfully!")
            print(f"{'='*60}")
            print(f"Remote: {SSH_HOST}:{SSH_PORT} -> {DB_HOST}:{DB_PORT}")
            print(f"Local:  127.0.0.1:{self.local_bind_port}")
            print(f"{'='*60}\n")
            print(f"Connect to database using:")
            print(f"  Host: 127.0.0.1")
            print(f"  Port: {self.local_bind_port}")
            print(f"\nPress Ctrl+C to stop the tunnel")
            print(f"{'='*60}\n")

            return self.local_bind_port

        except Exception as e:
            print(f"Error starting SSH tunnel: {e}")
            raise

    def stop(self):
        """Stop the SSH tunnel"""
        if self.tunnel:
            print("\nStopping SSH tunnel...")
            self.tunnel.stop()
            print("SSH tunnel closed")

    def is_active(self):
        """Check if tunnel is active"""
        return self.tunnel and self.tunnel.is_active

    def get_local_port(self):
        """Get the local bind port"""
        return self.local_bind_port


# Global tunnel manager instance
_tunnel_manager = None


def get_tunnel_manager():
    """Get or create the global tunnel manager instance"""
    global _tunnel_manager
    if _tunnel_manager is None:
        _tunnel_manager = SSHTunnelManager()
    return _tunnel_manager


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n\nReceived interrupt signal...")
    if _tunnel_manager:
        _tunnel_manager.stop()
    sys.exit(0)


def main():
    """Main function to run the tunnel as a standalone script"""
    global _tunnel_manager

    # Register signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)

    try:
        _tunnel_manager = SSHTunnelManager()
        _tunnel_manager.start()

        # Keep the tunnel running
        while _tunnel_manager.is_active():
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n\nShutting down...")
    except Exception as e:
        print(f"\nError: {e}")
    finally:
        if _tunnel_manager:
            _tunnel_manager.stop()


if __name__ == "__main__":
    main()
