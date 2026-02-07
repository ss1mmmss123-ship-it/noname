#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime

class DurakAPITester:
    def __init__(self, base_url="https://durak-pvp-game.preview.emergentagent.com"):
        self.base_url = base_url
        self.api = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.demo_user_id = 123456789
        self.demo_user_2_id = 987654321

    def log(self, message):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        self.log(f"🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                self.log(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, response.text
            else:
                self.log(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    self.log(f"   Error: {error_detail}")
                except:
                    self.log(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            self.log(f"❌ Failed - Network Error: {str(e)}")
            return False, {}

    def test_api_health(self):
        """Test API root endpoint"""
        success, response = self.run_test(
            "API Health Check",
            "GET", 
            "",
            200
        )
        return success

    def test_auth_demo_user(self):
        """Test authentication with demo user"""
        auth_data = {
            "telegram_id": self.demo_user_id,
            "username": "demo_user",
            "first_name": "Demo",
            "last_name": "Player",
            "photo_url": None,
            "auth_date": int(datetime.now().timestamp()),
            "hash": "dev_hash"
        }
        
        success, response = self.run_test(
            "Demo User Authentication",
            "POST",
            "auth/telegram",
            200,
            data=auth_data
        )
        
        if success and response.get('success'):
            self.log(f"   User created/found: {response['user']['username']}")
            return True
        return False

    def test_auth_second_user(self):
        """Create second user for matchmaking tests"""
        auth_data = {
            "telegram_id": self.demo_user_2_id,
            "username": "demo_user_2", 
            "first_name": "Demo2",
            "last_name": "Player2",
            "photo_url": None,
            "auth_date": int(datetime.now().timestamp()),
            "hash": "dev_hash"
        }
        
        success, response = self.run_test(
            "Second Demo User Authentication",
            "POST",
            "auth/telegram",
            200,
            data=auth_data
        )
        return success

    def test_matchmaking_join(self):
        """Test joining matchmaking"""
        success, response = self.run_test(
            "Join Matchmaking",
            "POST",
            "matchmaking/join",
            200,
            data={"telegram_id": self.demo_user_id}
        )
        
        if success:
            status = response.get('status')
            self.log(f"   Matchmaking status: {status}")
            return status in ['waiting', 'matched']
        return False

    def test_matchmaking_status(self):
        """Test matchmaking status check"""
        success, response = self.run_test(
            "Check Matchmaking Status",
            "GET",
            f"matchmaking/status/{self.demo_user_id}",
            200
        )
        
        if success:
            self.log(f"   Status: {response.get('status')}")
        return success

    def test_create_game_via_matchmaking(self):
        """Test game creation through matchmaking"""
        # First user joins
        success1, response1 = self.run_test(
            "User 1 Join Matchmaking",
            "POST",
            "matchmaking/join", 
            200,
            data={"telegram_id": self.demo_user_id}
        )
        
        if not success1:
            return False
            
        # Second user joins (should create match)
        success2, response2 = self.run_test(
            "User 2 Join Matchmaking (Create Game)",
            "POST", 
            "matchmaking/join",
            200,
            data={"telegram_id": self.demo_user_2_id}
        )
        
        if success2 and response2.get('status') == 'matched':
            game_id = response2.get('game_id')
            self.log(f"   Game created: {game_id}")
            return game_id
        return False

    def test_get_game(self, game_id):
        """Test getting game state"""
        success, response = self.run_test(
            "Get Game State",
            "GET",
            f"game/{game_id}",
            200,
            params={"telegram_id": self.demo_user_id}
        )
        
        if success:
            self.log(f"   Game state: {response.get('state')}")
            self.log(f"   Players: {len(response.get('players', []))}")
            self.log(f"   Deck size: {len(response.get('deck', []))}")
            self.log(f"   Current turn: {response.get('current_turn')}")
            return response
        return None

    def test_game_attack(self, game_id, player_id, game_state):
        """Test attack action"""
        # Get player's hand to select a card
        players = game_state.get('players', [])
        player = None
        for p in players:
            if p['telegram_id'] == player_id:
                player = p
                break
                
        if not player or not player.get('hand'):
            self.log("   No cards available for attack")
            return False
            
        # Use first card in hand
        attack_card = player['hand'][0]
        
        success, response = self.run_test(
            "Game Attack Action",
            "POST", 
            f"game/{game_id}/attack",
            200,
            data={
                "telegram_id": player_id,
                "card": attack_card
            }
        )
        
        if success:
            self.log(f"   Played attack card: {attack_card['rank']} of {attack_card['suit']}")
        return success

    def test_game_defend(self, game_id, defender_id, game_state):
        """Test defend action"""
        # Find defender and get a card that can defend
        players = game_state.get('players', [])
        defender = None
        for p in players:
            if p['telegram_id'] == defender_id:
                defender = p
                break
                
        if not defender or not defender.get('hand'):
            self.log("   Defender has no cards")
            return False
            
        # Try to use first card as defense (may fail validation, but test API)
        defense_card = defender['hand'][0]
        
        success, response = self.run_test(
            "Game Defense Action",
            "POST",
            f"game/{game_id}/defend", 
            200,
            data={
                "telegram_id": defender_id,
                "card": defense_card
            }
        )
        
        # Note: This may fail with 400 if card can't actually defend
        # We're testing that the API responds correctly
        if not success:
            self.log("   Defense failed (may be expected if card can't defend)")
        return True  # API responded, even if move was invalid

    def test_game_take(self, game_id, defender_id):
        """Test take cards action"""
        success, response = self.run_test(
            "Game Take Action",
            "POST",
            f"game/{game_id}/take",
            200,
            data={
                "telegram_id": defender_id,
                "action": "take"
            }
        )
        
        if success:
            self.log(f"   Take action successful, game_over: {response.get('game_over', False)}")
        return success

    def test_stats(self, user_id):
        """Test user statistics"""
        success, response = self.run_test(
            "User Statistics",
            "GET",
            f"stats/{user_id}",
            200
        )
        
        if success:
            self.log(f"   Games played: {response.get('games_played', 0)}")
            self.log(f"   Games won: {response.get('games_won', 0)}")
            self.log(f"   Win rate: {response.get('win_rate', 0)}%")
        return success

    def test_leave_matchmaking(self):
        """Test leaving matchmaking"""
        success, response = self.run_test(
            "Leave Matchmaking",
            "POST",
            "matchmaking/leave",
            200,
            data={"telegram_id": self.demo_user_id}
        )
        return success

def main():
    print("🃏 Starting Durak Game API Tests")
    print("=" * 50)
    
    tester = DurakAPITester()
    game_id = None
    
    # Basic API tests
    if not tester.test_api_health():
        print("❌ API Health check failed - stopping tests")
        return 1
    
    # Authentication tests
    if not tester.test_auth_demo_user():
        print("❌ Demo user authentication failed - stopping tests")
        return 1
        
    if not tester.test_auth_second_user():
        print("❌ Second user authentication failed - stopping tests")  
        return 1
    
    # Matchmaking tests
    if not tester.test_matchmaking_join():
        print("⚠️  Matchmaking join test failed")
    
    if not tester.test_matchmaking_status():
        print("⚠️  Matchmaking status check failed")
    
    # Game creation test
    game_id = tester.test_create_game_via_matchmaking()
    if not game_id:
        print("❌ Game creation via matchmaking failed")
    else:
        # Game state tests
        game_state = tester.test_get_game(game_id)
        if game_state:
            # Test game actions
            attacker_id = tester.demo_user_id if game_state.get('current_turn') == 0 else tester.demo_user_2_id
            defender_id = tester.demo_user_2_id if attacker_id == tester.demo_user_id else tester.demo_user_id
            
            tester.test_game_attack(game_id, attacker_id, game_state)
            
            # Get updated game state for defense test
            updated_game_state = tester.test_get_game(game_id)
            if updated_game_state:
                tester.test_game_defend(game_id, defender_id, updated_game_state)
                
                # Test take action (if defense failed)
                tester.test_game_take(game_id, defender_id)
    
    # Stats test
    tester.test_stats(tester.demo_user_id)
    
    # Cleanup
    tester.test_leave_matchmaking()
    
    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All backend tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())