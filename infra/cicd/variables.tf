variable "account_id" {
  type = string
  validation {
    condition     = can(regex("^[0-9]{12}$", var.account_id)) && var.account_id != "000000000000" && var.account_id == yamldecode(file("${path.module}/../../config.yaml")).aws.account_id
    error_message = "Supply the approved standalone AWS account ID."
  }
}

variable "create_oidc_provider" {
  description = "Create the GitHub provider only after confirming that it does not already exist."
  type        = bool
  default     = false
}


variable "github_subject" {
  description = "Reviewed GitHub OIDC owner and repository, including immutable IDs when enabled."
  type        = string
  validation {
    condition     = can(regex("^pradnyakapadne(@[0-9]+)?/vc-auotmation(@[0-9]+)?$", var.github_subject))
    error_message = "Restrict GitHub trust to the client repository."
  }
}
