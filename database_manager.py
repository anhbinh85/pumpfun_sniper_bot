"""Database manager for persistent token storage."""
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
import threading


class DatabaseManager:
    """Manages SQLite database for storing pending tokens."""
    
    def __init__(self, db_path: str = "sniper_bot.db"):
        """
        Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            # Create pending_tokens table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pending_tokens (
                    mint TEXT PRIMARY KEY,
                    bonding_curve TEXT NOT NULL,
                    token_data_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT NOT NULL DEFAULT 'PENDING',
                    CHECK (status IN ('PENDING', 'PROCESSED', 'REJECTED'))
                )
            """)
            
            # Create index on status and created_at for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_status_created 
                ON pending_tokens(status, created_at)
            """)
            
            conn.commit()
            conn.close()
    
    def add_token(self, mint: str, bonding_curve: str, token_data: dict) -> bool:
        """
        Add a token to the database.
        
        Args:
            mint: Token mint address
            bonding_curve: Bonding curve address
            token_data: Full token data dictionary from WebSocket payload
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path, check_same_thread=False)
                cursor = conn.cursor()
                
                # Convert token_data to JSON string
                token_data_json = json.dumps(token_data)
                
                # Insert token (ignore if already exists)
                cursor.execute("""
                    INSERT OR IGNORE INTO pending_tokens 
                    (mint, bonding_curve, token_data_json, status)
                    VALUES (?, ?, ?, 'PENDING')
                """, (mint, bonding_curve, token_data_json))
                
                conn.commit()
                conn.close()
                return True
        except Exception as e:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error adding token to database: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_mature_pending_tokens(self, wait_seconds: int) -> List[Dict]:
        """
        Get tokens that are mature (created_at + wait_seconds < now) and still pending.
        
        Args:
            wait_seconds: Minimum age in seconds for tokens to be considered mature
            
        Returns:
            List of dictionaries containing token data
        """
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path, check_same_thread=False)
                cursor = conn.cursor()
                
                # Query for mature pending tokens
                # Use julianday for reliable datetime arithmetic: (now - created_at) >= wait_seconds
                cursor.execute("""
                    SELECT mint, bonding_curve, token_data_json, created_at
                    FROM pending_tokens
                    WHERE status = 'PENDING'
                    AND (julianday('now') - julianday(created_at)) * 86400.0 >= ?
                    ORDER BY created_at ASC
                """, (float(wait_seconds),))
                
                rows = cursor.fetchall()
                conn.close()
                
                # Convert rows to dictionaries
                result = []
                for row in rows:
                    mint, bonding_curve, token_data_json, created_at = row
                    try:
                        token_data = json.loads(token_data_json)
                        result.append({
                            "mint": mint,
                            "bonding_curve": bonding_curve,
                            "token_data": token_data,
                            "created_at": created_at
                        })
                    except json.JSONDecodeError as e:
                        from datetime import datetime
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        print(f"[{timestamp}] ⚠️  Error parsing token_data_json for {mint}: {e}")
                        continue
                
                return result
        except Exception as e:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error fetching mature tokens: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def update_status(self, mint: str, status: str) -> bool:
        """
        Update token status.
        
        Args:
            mint: Token mint address
            status: New status ('PENDING', 'PROCESSED', 'REJECTED')
            
        Returns:
            True if successful, False otherwise
        """
        if status not in ('PENDING', 'PROCESSED', 'REJECTED'):
            raise ValueError(f"Invalid status: {status}")
        
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path, check_same_thread=False)
                cursor = conn.cursor()
                
                cursor.execute("""
                    UPDATE pending_tokens
                    SET status = ?
                    WHERE mint = ?
                """, (status, mint))
                
                conn.commit()
                conn.close()
                return True
        except Exception as e:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error updating token status: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_token(self, mint: str) -> Optional[Dict]:
        """
        Get a specific token by mint address.
        
        Args:
            mint: Token mint address
            
        Returns:
            Dictionary containing token data, or None if not found
        """
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path, check_same_thread=False)
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT mint, bonding_curve, token_data_json, created_at, status
                    FROM pending_tokens
                    WHERE mint = ?
                """, (mint,))
                
                row = cursor.fetchone()
                conn.close()
                
                if row is None:
                    return None
                
                mint, bonding_curve, token_data_json, created_at, status = row
                token_data = json.loads(token_data_json)
                
                return {
                    "mint": mint,
                    "bonding_curve": bonding_curve,
                    "token_data": token_data,
                    "created_at": created_at,
                    "status": status
                }
        except Exception as e:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] ⚠️  Error fetching token: {e}")
            import traceback
            traceback.print_exc()
            return None

