from flask import Flask, jsonify
import os
import requests

app = Flask(__name__)

# --- K8s API 서버 접근을 위한 상수 ---
# K8s가 파드 내부에 자동으로 주입해 주는 파일 경로들입니다.
SERVICE_ACCOUNT_PATH = "/var/run/secrets/kubernetes.io/serviceaccount"
TOKEN_PATH = os.path.join(SERVICE_ACCOUNT_PATH, "token")
CACERT_PATH = os.path.join(SERVICE_ACCOUNT_PATH, "ca.crt")

# K8s가 환경 변수로 주입해 주는 API 서버 주소
APISERVER_HOST = os.environ.get("KUBERNETES_SERVICE_HOST")
APISERVER_PORT = os.environ.get("KUBERNETES_SERVICE_PORT_HTTPS")
APISERVER_URL = f"https://{APISERVER_HOST}:{APISERVER_PORT}"


@app.route('/')
def hello():
    """기본 'Hello World' 응답"""
    pod_name = os.environ.get('HOSTNAME', 'Unknown Pod')
    return f"Hello from Pod: {pod_name}!"


@app.route('/get-pods')
def get_pods_in_default():
    """
    K8s API 서버에 'default' 네임스페이스의 파드 목록을 요청합니다.
    """
    # 1. 'default' SA의 토큰을 파일에서 읽어옵니다.
    try:
        with open(TOKEN_PATH, 'r') as f:
            token = f.read()
    except FileNotFoundError:
        return jsonify({"error": "SA 토큰 파일을 찾을 수 없습니다."}), 500

    # 2. HTTP 헤더에 토큰을 포함시킵니다.
    headers = {
        "Authorization": f"Bearer {token}"
    }

    # 3. 'default' 네임스페이스의 파드 목록을 요청하는 API 엔드포인트
    target_url = f"{APISERVER_URL}/api/v1/namespaces/default/pods"

    try:
        # 4. API 서버 호출 (SSL 검증을 위해 ca.crt 사용)
        response = requests.get(target_url, headers=headers, verify=CACERT_PATH)
        
        # 5. 응답 상태 코드 확인
        if response.status_code == 200:
            # 성공 시, 파드 목록을 JSON으로 반환
            return jsonify(response.json())
        else:
            # 실패 시 (403 Forbidden 등), 오류 메시지 반환
            return jsonify({
                "error": "API 서버 호출 실패",
                "status_code": response.status_code,
                "response_text": response.text
            }), response.status_code

    except Exception as e:
        return jsonify({"error": "API 호출 중 예외 발생", "message": str(e)}), 500


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000)
