# network.tf: 앱 서버의 보안 그룹입니다(05-03).
# V21 ② 고침: SSH(22번)를 관리망 대역(var.admin_cidr)에만 엽니다(fixes/V21.patch).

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

  ingress {
    description = "ssh from admin network"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }

  egress {
    description = "all egress"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
