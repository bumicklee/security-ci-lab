# instance.tf: 앱 서버 EC2 인스턴스입니다(05-03).
# V21 ③: 인스턴스 메타데이터 서비스 v1(IMDSv1)을 허용합니다(fixes/V21.patch에서 고침).
# Checkov CKV_AWS_79가 잡을 것으로 예상합니다.

resource "aws_instance" "app" {
  ami                    = var.ami_id
  instance_type          = "t3.micro"
  vpc_security_group_ids = [aws_security_group.app.id]

  # V21 ③: http_tokens = "optional"이면 토큰 없는 v1 요청도 받습니다.
  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "optional"
  }

  tags = {
    Name = "shop-api-app"
  }
}
