"""
Basic tests for Shakespeare RAG API
"""
import pytest
import requests
import json


def test_api_health():
    """Test that the API is running and healthy"""
    response = requests.get("http://localhost:8000/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    print("✅ Health check passed")


def test_ask_endpoint():
    """Test the main ask endpoint with a simple question"""
    question = "Who is Hamlet?"

    response = requests.post(
        "http://localhost:8000/api/ask",
        json={"question": question}
    )

    assert response.status_code == 200
    data = response.json()

    # Check response structure
    assert "question" in data
    assert "answer" in data
    assert "sources" in data
    assert "metadata" in data
    assert "processing_time" in data

    # Check that we got an actual answer
    assert len(data["answer"]) > 0
    assert data["question"] == question

    print(f"✅ Ask endpoint test passed")
    print(f"   Question: {question}")
    print(f"   Answer length: {len(data['answer'])} characters")
    print(f"   Processing time: {data['processing_time']:.2f} seconds")


def test_examples_endpoint():
    """Test that examples endpoint returns expected structure"""
    response = requests.get("http://localhost:8000/api/examples")
    assert response.status_code == 200
    data = response.json()

    # Check that we have example categories
    assert "character_analysis" in data
    assert "theme_exploration" in data
    assert len(data["character_analysis"]) > 0

    print("✅ Examples endpoint test passed")


def test_empty_question():
    """Test that empty questions are handled properly"""
    response = requests.post(
        "http://localhost:8000/api/ask",
        json={"question": ""}
    )

    # Should return 422 for validation error
    assert response.status_code == 422
    print("✅ Empty question validation passed")


def test_shakespeare_content():
    """Test that the API returns Shakespeare-related content"""
    response = requests.post(
        "http://localhost:8000/api/ask",
        json={"question": "What is 'To be or not to be' about?"}
    )

    assert response.status_code == 200
    data = response.json()

    # Check that answer mentions Hamlet (since it's from Hamlet)
    assert "Hamlet" in data["answer"] or "hamlet" in data["answer"].lower()

    # Check that we have sources
    assert len(data["sources"]) > 0

    # Check metadata shows Hamlet was referenced
    if "works_referenced" in data["metadata"]:
        works = data["metadata"]["works_referenced"]
        assert "Hamlet" in works or any("hamlet" in w.lower() for w in works)

    print("✅ Shakespeare content test passed")


if __name__ == "__main__":
    print("\n🧪 Running Basic Shakespeare RAG API Tests\n")
    print("=" * 50)

    # Check if API is running
    try:
        requests.get("http://localhost:8000/", timeout=2)
    except requests.exceptions.ConnectionError:
        print("❌ API is not running! Please start the server first:")
        print("   cd backend && python -m app.main")
        exit(1)

    # Run tests
    test_functions = [
        test_api_health,
        test_ask_endpoint,
        test_examples_endpoint,
        test_empty_question,
        test_shakespeare_content
    ]

    failed = 0
    for test in test_functions:
        try:
            test()
        except AssertionError as e:
            print(f"❌ {test.__name__} failed: {str(e)}")
            failed += 1
        except Exception as e:
            print(f"❌ {test.__name__} error: {str(e)}")
            failed += 1

    print("\n" + "=" * 50)
    if failed == 0:
        print("✅ All tests passed!")
    else:
        print(f"❌ {failed} test(s) failed")
        exit(1)