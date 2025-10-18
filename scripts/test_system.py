#!/usr/bin/env python3
"""Test system functionality script."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import time
from app.config import settings
import structlog

logger = structlog.get_logger()


def test_api_health():
    """Test API health endpoint."""
    try:
        response = requests.get(f"http://localhost:{settings.api_port}/health")
        response.raise_for_status()
        
        health_data = response.json()
        logger.info(f"API health check passed: {health_data}")
        return True
        
    except Exception as e:
        logger.error(f"API health check failed: {e}")
        return False


def test_url_ingestion():
    """Test URL ingestion."""
    try:
        test_url = "https://en.wikipedia.org/wiki/Machine_learning"
        
        # Submit URL for ingestion
        response = requests.post(
            f"http://localhost:{settings.api_port}/ingest/url",
            json={"url": test_url}
        )
        response.raise_for_status()
        
        ingest_data = response.json()
        job_id = ingest_data["job_id"]
        
        logger.info(f"URL ingestion submitted: {ingest_data}")
        
        # Wait for processing
        max_wait = 300  # 5 minutes
        wait_time = 0
        
        while wait_time < max_wait:
            status_response = requests.get(
                f"http://localhost:{settings.api_port}/ingest/status/{job_id}"
            )
            status_response.raise_for_status()
            
            status_data = status_response.json()
            logger.info(f"Processing status: {status_data}")
            
            if status_data["status"] == "completed":
                logger.info("URL processing completed successfully")
                return True
            elif status_data["status"] == "failed":
                logger.error(f"URL processing failed: {status_data.get('error_message')}")
                return False
            
            time.sleep(10)
            wait_time += 10
        
        logger.error("URL processing timed out")
        return False
        
    except Exception as e:
        logger.error(f"URL ingestion test failed: {e}")
        return False


def test_query():
    """Test query functionality."""
    try:
        test_query = "What is machine learning?"
        
        response = requests.post(
            f"http://localhost:{settings.api_port}/query/",
            json={"query": test_query}
        )
        response.raise_for_status()
        
        query_data = response.json()
        logger.info(f"Query test passed: {query_data}")
        
        return True
        
    except Exception as e:
        logger.error(f"Query test failed: {e}")
        return False


def main():
    """Main test function."""
    logger.info("Starting system tests...")
    
    tests = [
        ("API Health Check", test_api_health),
        ("URL Ingestion", test_url_ingestion),
        ("Query Functionality", test_query)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"Running test: {test_name}")
        try:
            result = test_func()
            results.append((test_name, result))
            logger.info(f"Test {test_name}: {'PASSED' if result else 'FAILED'}")
        except Exception as e:
            logger.error(f"Test {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    logger.info(f"Test Summary: {passed}/{total} tests passed")
    
    for test_name, result in results:
        status = "PASSED" if result else "FAILED"
        logger.info(f"  {test_name}: {status}")
    
    if passed == total:
        logger.info("All tests passed!")
        sys.exit(0)
    else:
        logger.error("Some tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
