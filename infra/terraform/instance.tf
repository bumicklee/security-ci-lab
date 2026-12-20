# instance.tf: 앱 서버 EC2 인스턴스입니다(05-03).
# V21 ③ 고침: 메타데이터 요청에 토큰(IMDSv2)을 요구합니다(fixes/V21.patch).

resource "aws_instance" "app" {
  ami                    = var.ami_id
  instance_type          = "t3.micro"
  vpc_security_group_ids = [aws_security_group.app.id]

  # http_tokens = "required"면 토큰 없는 v1 요청을 받지 않습니다.
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  # 루트 볼륨 암호화(Checkov CKV_AWS_8)
  root_block_device {
    encrypted = true
  }

  tags = {
    Name = "shop-api-app"
  }
}
