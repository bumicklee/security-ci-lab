# network.tf: 앱 서버의 보안 그룹입니다(05-03).
# V21 ②: SSH(22번)를 0.0.0.0/0, 즉 인터넷 전체에 엽니다(fixes/V21.patch에서 고침).
# Checkov CKV_AWS_24가 잡을 것으로 예상합니다.

resource "aws_security_group" "app" {
  name        = "shop-api-app"
  description = "shop-api app server"

  ingress {
    description = "app http"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["203.0.113.0/24"]
  }

  # V21 ②: SSH를 모든 주소에 엽니다.
  ingress {
    description = "ssh"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "all egress"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
