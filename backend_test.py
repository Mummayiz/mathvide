import requests
import json
import io
from PIL import Image
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')

# Get backend URL from environment
BACKEND_URL = os.getenv('REACT_APP_BACKEND_URL', 'http://localhost:8001')
API_BASE_URL = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE_URL}")
print("=" * 80)

# Store test data
test_problem_id = None

def create_test_image():
    """Create a simple test image"""
    img = Image.new('RGB', (200, 100), color='white')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    return img_bytes

def test_health_check():
    """Test 1: GET /api/ - Health check"""
    print("\n[TEST 1] Health Check - GET /api/")
    print("-" * 80)
    
    try:
        response = requests.get(f"{API_BASE_URL}/", timeout=10)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get("message") == "AI Math Problem Solver API" and data.get("status") == "running":
                print("✅ PASSED: Health check endpoint working correctly")
                return True
            else:
                print("❌ FAILED: Unexpected response format")
                return False
        else:
            print(f"❌ FAILED: Expected status 200, got {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ FAILED: Exception occurred - {str(e)}")
        return False

def test_solve_problem():
    """Test 2: POST /api/solve - Upload image and solve math problem"""
    global test_problem_id
    
    print("\n[TEST 2] Solve Problem - POST /api/solve")
    print("-" * 80)
    
    try:
        # Create test image
        test_image = create_test_image()
        files = {'file': ('math_problem.png', test_image, 'image/png')}
        
        response = requests.post(f"{API_BASE_URL}/solve", files=files, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response Keys: {list(data.keys())}")
            print(f"Problem ID: {data.get('id')}")
            print(f"Problem Text: {data.get('problem_text')}")
            print(f"Confidence: {data.get('confidence')}")
            print(f"Final Answer: {data.get('solution', {}).get('final_answer')}")
            print(f"Number of Steps: {len(data.get('solution', {}).get('steps', []))}")
            
            # Store problem ID for later tests
            test_problem_id = data.get('id')
            
            # Verify response structure
            required_fields = ['id', 'problem_text', 'confidence', 'solution', 'created_at']
            missing_fields = [field for field in required_fields if field not in data]
            
            if missing_fields:
                print(f"❌ FAILED: Missing required fields: {missing_fields}")
                return False
            
            # Verify solution structure
            solution = data.get('solution', {})
            if 'steps' not in solution or 'final_answer' not in solution or 'verification' not in solution:
                print("❌ FAILED: Solution missing required fields (steps, final_answer, verification)")
                return False
            
            # Check if steps are present and detailed
            steps = solution.get('steps', [])
            if len(steps) < 2:
                print(f"❌ FAILED: Expected at least 2 solution steps, got {len(steps)}")
                return False
            
            # Verify each step has required fields
            for i, step in enumerate(steps):
                if 'description' not in step or 'equation' not in step or 'reasoning' not in step:
                    print(f"❌ FAILED: Step {i+1} missing required fields")
                    return False
            
            print("✅ PASSED: Problem solved successfully with Gemini AI")
            print(f"   - Problem extracted: {data.get('problem_text')}")
            print(f"   - Confidence: {data.get('confidence')}")
            print(f"   - Solution steps: {len(steps)}")
            print(f"   - Final answer: {solution.get('final_answer')}")
            return True
        else:
            print(f"❌ FAILED: Expected status 200, got {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ FAILED: Exception occurred - {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_mongodb_storage():
    """Test 3: Verify data is stored in MongoDB"""
    print("\n[TEST 3] MongoDB Storage Verification")
    print("-" * 80)
    
    try:
        from pymongo import MongoClient
        
        # Connect to MongoDB
        client = MongoClient('mongodb://localhost:27017')
        db = client['test_database']
        collection = db['math_problems']
        
        # Check if our test problem exists
        if test_problem_id:
            problem = collection.find_one({"id": test_problem_id})
            if problem:
                print(f"✅ PASSED: Problem found in MongoDB")
                print(f"   - Problem ID: {problem.get('id')}")
                print(f"   - Problem Text: {problem.get('problem_text')}")
                print(f"   - Has solution: {'solution' in problem}")
                print(f"   - Has image_data: {'image_data' in problem}")
                return True
            else:
                print(f"❌ FAILED: Problem with ID {test_problem_id} not found in MongoDB")
                return False
        else:
            print("❌ FAILED: No test problem ID available")
            return False
    except Exception as e:
        print(f"❌ FAILED: Exception occurred - {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_get_history():
    """Test 4: GET /api/history - Get all solved problems"""
    print("\n[TEST 4] Get History - GET /api/history")
    print("-" * 80)
    
    try:
        response = requests.get(f"{API_BASE_URL}/history", timeout=10)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Number of problems in history: {len(data)}")
            
            if len(data) == 0:
                print("❌ FAILED: History is empty, expected at least 1 problem")
                return False
            
            # Verify our test problem is in history
            found = False
            for item in data:
                if item.get('id') == test_problem_id:
                    found = True
                    print(f"✅ Test problem found in history:")
                    print(f"   - ID: {item.get('id')}")
                    print(f"   - Problem: {item.get('problem_text')}")
                    print(f"   - Confidence: {item.get('confidence')}")
                    print(f"   - Preview Answer: {item.get('preview_answer')}")
                    print(f"   - Created At: {item.get('created_at')}")
                    
                    # Verify required fields
                    required_fields = ['id', 'problem_text', 'confidence', 'created_at', 'preview_answer']
                    missing_fields = [field for field in required_fields if field not in item]
                    
                    if missing_fields:
                        print(f"❌ FAILED: Missing required fields in history item: {missing_fields}")
                        return False
                    
                    break
            
            if found:
                print("✅ PASSED: History endpoint working correctly")
                return True
            else:
                print(f"❌ FAILED: Test problem {test_problem_id} not found in history")
                return False
        else:
            print(f"❌ FAILED: Expected status 200, got {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ FAILED: Exception occurred - {str(e)}")
        return False

def test_get_solution():
    """Test 5: GET /api/solution/{problem_id} - Get specific solution"""
    print("\n[TEST 5] Get Solution - GET /api/solution/{problem_id}")
    print("-" * 80)
    
    if not test_problem_id:
        print("❌ FAILED: No test problem ID available")
        return False
    
    try:
        response = requests.get(f"{API_BASE_URL}/solution/{test_problem_id}", timeout=10)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Problem ID: {data.get('id')}")
            print(f"Problem Text: {data.get('problem_text')}")
            
            # Verify complete solution structure
            solution = data.get('solution', {})
            steps = solution.get('steps', [])
            
            print(f"Number of solution steps: {len(steps)}")
            print(f"Final Answer: {solution.get('final_answer')}")
            print(f"Verification: {solution.get('verification')}")
            
            # Verify all required fields
            required_fields = ['id', 'problem_text', 'confidence', 'solution', 'created_at']
            missing_fields = [field for field in required_fields if field not in data]
            
            if missing_fields:
                print(f"❌ FAILED: Missing required fields: {missing_fields}")
                return False
            
            # Verify solution has all steps
            if len(steps) < 2:
                print(f"❌ FAILED: Expected at least 2 steps, got {len(steps)}")
                return False
            
            print("✅ PASSED: Solution retrieved successfully with all details")
            return True
        else:
            print(f"❌ FAILED: Expected status 200, got {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ FAILED: Exception occurred - {str(e)}")
        return False

def test_delete_problem():
    """Test 6: DELETE /api/history/{problem_id} - Delete a problem"""
    print("\n[TEST 6] Delete Problem - DELETE /api/history/{problem_id}")
    print("-" * 80)
    
    if not test_problem_id:
        print("❌ FAILED: No test problem ID available")
        return False
    
    try:
        response = requests.delete(f"{API_BASE_URL}/history/{test_problem_id}", timeout=10)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200:
            data = response.json()
            if 'message' in data and 'deleted' in data['message'].lower():
                print("✅ Delete request successful")
                
                # Verify deletion by trying to fetch the problem again
                verify_response = requests.get(f"{API_BASE_URL}/solution/{test_problem_id}", timeout=10)
                if verify_response.status_code == 404:
                    print("✅ PASSED: Problem successfully deleted from database")
                    return True
                else:
                    print(f"❌ FAILED: Problem still exists after deletion (status: {verify_response.status_code})")
                    return False
            else:
                print("❌ FAILED: Unexpected response message")
                return False
        else:
            print(f"❌ FAILED: Expected status 200, got {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ FAILED: Exception occurred - {str(e)}")
        return False

def test_gemini_integration():
    """Test 7: Verify Gemini AI is actually being called and returning real solutions"""
    print("\n[TEST 7] Gemini AI Integration Verification")
    print("-" * 80)
    
    try:
        # Create another test to verify Gemini is working
        test_image = create_test_image()
        files = {'file': ('math_test.png', test_image, 'image/png')}
        
        response = requests.post(f"{API_BASE_URL}/solve", files=files, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            solution = data.get('solution', {})
            steps = solution.get('steps', [])
            
            # Check if solution looks like it came from Gemini (not fallback)
            # Fallback has generic messages like "Problem Analysis" and "Solution Computed"
            is_fallback = False
            for step in steps:
                if "Problem Analysis" in step.get('description', '') or "Solution Computed" in step.get('description', ''):
                    is_fallback = True
                    break
            
            if is_fallback:
                print("⚠️  WARNING: Solution appears to be using fallback (Gemini may not be responding)")
                print("   This could indicate:")
                print("   - Gemini API key issue")
                print("   - Gemini API rate limiting")
                print("   - Network connectivity issue")
                return False
            else:
                print("✅ PASSED: Gemini AI is generating real step-by-step solutions")
                print(f"   - Generated {len(steps)} detailed steps")
                print(f"   - First step: {steps[0].get('description')}")
                return True
        else:
            print(f"❌ FAILED: Could not test Gemini integration (status: {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ FAILED: Exception occurred - {str(e)}")
        return False

def run_all_tests():
    """Run all backend tests in sequence"""
    print("\n" + "=" * 80)
    print("AI MATH PROBLEM SOLVER - BACKEND API TESTS")
    print("=" * 80)
    
    results = {
        "Health Check": test_health_check(),
        "Solve Problem (POST /api/solve)": test_solve_problem(),
        "MongoDB Storage": test_mongodb_storage(),
        "Get History (GET /api/history)": test_get_history(),
        "Get Solution (GET /api/solution/:id)": test_get_solution(),
        "Delete Problem (DELETE /api/history/:id)": test_delete_problem(),
        "Gemini AI Integration": test_gemini_integration()
    }
    
    # Print summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{status}: {test_name}")
    
    print("-" * 80)
    print(f"Total: {passed}/{total} tests passed")
    print("=" * 80)
    
    return passed == total

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
