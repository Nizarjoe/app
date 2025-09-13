#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Multifunctional Mobile App
Tests Authentication, Financial Management, and Schedule Management APIs
"""

import requests
import json
from datetime import datetime, timedelta
import uuid
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')

# Get backend URL from frontend environment
BACKEND_URL = os.getenv('EXPO_PUBLIC_BACKEND_URL', 'https://allrounder.preview.emergentagent.com')
API_BASE_URL = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE_URL}")

class BackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.auth_token = None
        self.test_username = f"testuser_{uuid.uuid4().hex[:8]}"
        self.test_password = "testpass123"
        self.results = {
            'auth': {'passed': 0, 'failed': 0, 'errors': []},
            'finance': {'passed': 0, 'failed': 0, 'errors': []},
            'schedule': {'passed': 0, 'failed': 0, 'errors': []},
        }
    
    def log_result(self, category, test_name, success, message=""):
        if success:
            self.results[category]['passed'] += 1
            print(f"✅ {test_name}: PASSED")
        else:
            self.results[category]['failed'] += 1
            self.results[category]['errors'].append(f"{test_name}: {message}")
            print(f"❌ {test_name}: FAILED - {message}")
    
    def test_authentication(self):
        print("\n=== Testing Authentication System ===")
        
        # Test 1: User Login/Registration
        try:
            login_data = {
                "username": self.test_username,
                "password": self.test_password
            }
            response = self.session.post(f"{API_BASE_URL}/auth/login", json=login_data)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and data.get('token'):
                    self.auth_token = data['token']
                    self.log_result('auth', 'User Login/Registration', True)
                else:
                    self.log_result('auth', 'User Login/Registration', False, f"Invalid response: {data}")
            else:
                self.log_result('auth', 'User Login/Registration', False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('auth', 'User Login/Registration', False, str(e))
        
        # Test 2: Token Verification
        if self.auth_token:
            try:
                headers = {"Authorization": f"Bearer {self.auth_token}"}
                response = self.session.get(f"{API_BASE_URL}/auth/verify", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('valid') and data.get('username') == self.test_username:
                        self.log_result('auth', 'Token Verification', True)
                    else:
                        self.log_result('auth', 'Token Verification', False, f"Invalid verification response: {data}")
                else:
                    self.log_result('auth', 'Token Verification', False, f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_result('auth', 'Token Verification', False, str(e))
        
        # Test 3: Invalid Token Handling
        try:
            headers = {"Authorization": "Bearer invalid_token_123"}
            response = self.session.get(f"{API_BASE_URL}/auth/verify", headers=headers)
            
            if response.status_code == 401:
                self.log_result('auth', 'Invalid Token Handling', True)
            else:
                self.log_result('auth', 'Invalid Token Handling', False, f"Expected 401, got {response.status_code}")
        except Exception as e:
            self.log_result('auth', 'Invalid Token Handling', False, str(e))
    
    def test_financial_management(self):
        print("\n=== Testing Financial Management API ===")
        
        if not self.auth_token:
            print("❌ Skipping financial tests - no auth token")
            return
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Test 1: Add Income Record
        try:
            income_data = {
                "type": "income",
                "amount": 5000.0,
                "category": "Salary",
                "description": "Monthly salary payment"
            }
            response = self.session.post(f"{API_BASE_URL}/finance/record", json=income_data, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('type') == 'income' and data.get('amount') == 5000.0:
                    self.log_result('finance', 'Add Income Record', True)
                else:
                    self.log_result('finance', 'Add Income Record', False, f"Invalid response data: {data}")
            else:
                self.log_result('finance', 'Add Income Record', False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('finance', 'Add Income Record', False, str(e))
        
        # Test 2: Add Expense Record
        try:
            expense_data = {
                "type": "expense",
                "amount": 1500.0,
                "category": "Food",
                "description": "Grocery shopping"
            }
            response = self.session.post(f"{API_BASE_URL}/finance/record", json=expense_data, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('type') == 'expense' and data.get('amount') == 1500.0:
                    self.log_result('finance', 'Add Expense Record', True)
                else:
                    self.log_result('finance', 'Add Expense Record', False, f"Invalid response data: {data}")
            else:
                self.log_result('finance', 'Add Expense Record', False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('finance', 'Add Expense Record', False, str(e))
        
        # Test 3: Get Financial Records
        try:
            response = self.session.get(f"{API_BASE_URL}/finance/records", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 2:
                    self.log_result('finance', 'Get Financial Records', True)
                else:
                    self.log_result('finance', 'Get Financial Records', False, f"Expected list with records, got: {data}")
            else:
                self.log_result('finance', 'Get Financial Records', False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('finance', 'Get Financial Records', False, str(e))
        
        # Test 4: Get Financial Summary
        try:
            response = self.session.get(f"{API_BASE_URL}/finance/summary", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                expected_keys = ['total_income', 'total_expense', 'balance', 'categories']
                if all(key in data for key in expected_keys):
                    if data['total_income'] >= 5000 and data['total_expense'] >= 1500:
                        self.log_result('finance', 'Get Financial Summary', True)
                    else:
                        self.log_result('finance', 'Get Financial Summary', False, f"Incorrect calculations: {data}")
                else:
                    self.log_result('finance', 'Get Financial Summary', False, f"Missing keys in response: {data}")
            else:
                self.log_result('finance', 'Get Financial Summary', False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('finance', 'Get Financial Summary', False, str(e))
        
        # Test 5: Unauthorized Access
        try:
            response = self.session.get(f"{API_BASE_URL}/finance/records")
            
            if response.status_code == 403:  # FastAPI returns 403 for missing auth
                self.log_result('finance', 'Unauthorized Access Protection', True)
            else:
                self.log_result('finance', 'Unauthorized Access Protection', False, f"Expected 403, got {response.status_code}")
        except Exception as e:
            self.log_result('finance', 'Unauthorized Access Protection', False, str(e))
    
    def test_schedule_management(self):
        print("\n=== Testing Schedule Management API ===")
        
        if not self.auth_token:
            print("❌ Skipping schedule tests - no auth token")
            return
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        schedule_id = None
        
        # Test 1: Create Schedule
        try:
            schedule_data = {
                "title": "Team Meeting",
                "description": "Weekly team sync meeting",
                "date": (datetime.now() + timedelta(days=1)).isoformat(),
                "repeat_type": "weekly"
            }
            response = self.session.post(f"{API_BASE_URL}/schedule", json=schedule_data, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('title') == 'Team Meeting' and data.get('id'):
                    schedule_id = data['id']
                    self.log_result('schedule', 'Create Schedule', True)
                else:
                    self.log_result('schedule', 'Create Schedule', False, f"Invalid response data: {data}")
            else:
                self.log_result('schedule', 'Create Schedule', False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('schedule', 'Create Schedule', False, str(e))
        
        # Test 2: Get Schedules
        try:
            response = self.session.get(f"{API_BASE_URL}/schedule", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 1:
                    self.log_result('schedule', 'Get Schedules', True)
                else:
                    self.log_result('schedule', 'Get Schedules', False, f"Expected list with schedules, got: {data}")
            else:
                self.log_result('schedule', 'Get Schedules', False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('schedule', 'Get Schedules', False, str(e))
        
        # Test 3: Complete Schedule
        if schedule_id:
            try:
                response = self.session.put(f"{API_BASE_URL}/schedule/{schedule_id}/complete", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success'):
                        self.log_result('schedule', 'Complete Schedule', True)
                    else:
                        self.log_result('schedule', 'Complete Schedule', False, f"Invalid response: {data}")
                else:
                    self.log_result('schedule', 'Complete Schedule', False, f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_result('schedule', 'Complete Schedule', False, str(e))
        
        # Test 4: Complete Non-existent Schedule
        try:
            fake_id = str(uuid.uuid4())
            response = self.session.put(f"{API_BASE_URL}/schedule/{fake_id}/complete", headers=headers)
            
            if response.status_code == 404:
                self.log_result('schedule', 'Complete Non-existent Schedule', True)
            else:
                self.log_result('schedule', 'Complete Non-existent Schedule', False, f"Expected 404, got {response.status_code}")
        except Exception as e:
            self.log_result('schedule', 'Complete Non-existent Schedule', False, str(e))
        
        # Test 5: Unauthorized Access
        try:
            response = self.session.get(f"{API_BASE_URL}/schedule")
            
            if response.status_code == 403:  # FastAPI returns 403 for missing auth
                self.log_result('schedule', 'Unauthorized Access Protection', True)
            else:
                self.log_result('schedule', 'Unauthorized Access Protection', False, f"Expected 403, got {response.status_code}")
        except Exception as e:
            self.log_result('schedule', 'Unauthorized Access Protection', False, str(e))
    
    def test_user_isolation(self):
        print("\n=== Testing User Data Isolation ===")
        
        # Create second user
        test_username2 = f"testuser2_{uuid.uuid4().hex[:8]}"
        test_password2 = "testpass456"
        
        try:
            # Login as second user
            login_data = {
                "username": test_username2,
                "password": test_password2
            }
            response = self.session.post(f"{API_BASE_URL}/auth/login", json=login_data)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and data.get('token'):
                    auth_token2 = data['token']
                    headers2 = {"Authorization": f"Bearer {auth_token2}"}
                    
                    # Check that second user doesn't see first user's data
                    response = self.session.get(f"{API_BASE_URL}/finance/records", headers=headers2)
                    if response.status_code == 200:
                        data = response.json()
                        if isinstance(data, list) and len(data) == 0:
                            self.log_result('auth', 'User Data Isolation', True)
                        else:
                            self.log_result('auth', 'User Data Isolation', False, f"Second user can see first user's data: {data}")
                    else:
                        self.log_result('auth', 'User Data Isolation', False, f"Failed to get records for second user: {response.status_code}")
                else:
                    self.log_result('auth', 'User Data Isolation', False, "Failed to create second user")
            else:
                self.log_result('auth', 'User Data Isolation', False, f"Failed to login second user: {response.status_code}")
        except Exception as e:
            self.log_result('auth', 'User Data Isolation', False, str(e))
    
    def run_all_tests(self):
        print("🚀 Starting Comprehensive Backend API Testing")
        print(f"Backend URL: {API_BASE_URL}")
        print(f"Test User: {self.test_username}")
        
        self.test_authentication()
        self.test_financial_management()
        self.test_schedule_management()
        self.test_user_isolation()
        
        self.print_summary()
    
    def print_summary(self):
        print("\n" + "="*60)
        print("📊 TEST SUMMARY")
        print("="*60)
        
        total_passed = sum(cat['passed'] for cat in self.results.values())
        total_failed = sum(cat['failed'] for cat in self.results.values())
        total_tests = total_passed + total_failed
        
        for category, results in self.results.items():
            passed = results['passed']
            failed = results['failed']
            total = passed + failed
            print(f"{category.upper()}: {passed}/{total} passed")
            
            if results['errors']:
                print(f"  Errors:")
                for error in results['errors']:
                    print(f"    - {error}")
        
        print(f"\nOVERALL: {total_passed}/{total_tests} tests passed")
        
        if total_failed == 0:
            print("🎉 ALL TESTS PASSED!")
        else:
            print(f"⚠️  {total_failed} tests failed")
        
        return total_failed == 0

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    exit(0 if success else 1)