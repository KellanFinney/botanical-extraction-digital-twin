class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Add more detailed logging
        print(f"\nIncoming {request.method} request to: {request.path}")
        print(f"Headers: {dict(request.headers)}")
        print(f"Content Type: {request.headers.get('Content-Type', 'Not specified')}")
        
        response = self.get_response(request)
        
        print(f"Response status: {response.status_code}")
        print(f"Response Content-Type: {response.headers.get('Content-Type', 'Not specified')}")
        
        return response 