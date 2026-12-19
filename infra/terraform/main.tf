# main.tf: V21 실습용 Terraform입니다(05-03). 검사만 하고 apply하지 않습니다.
# 클라우드 계정이 필요 없습니다. 계정 번호는 문서용 111122223333입니다.
# 검사: make scan-trivy-config, make scan-checkov
terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0" # TODO(P2 확인): 검사 시점의 AWS 공급자 주 판
    }
  }
}

provider "aws" {
  region = var.region

  # 실제 AWS에 연결하지 않게 막는 설정입니다. plan·apply를 하지 않습니다.
  skip_credentials_validation = true
  skip_requesting_account_id  = true
  skip_metadata_api_check     = true
  allowed_account_ids         = ["111122223333"]
}
