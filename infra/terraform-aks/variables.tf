variable "subscription_id" {
  description = "Azure subscription for the new AKS infrastructure."
  type        = string
}

variable "location" {
  description = "Azure region; verify VM availability and quota before applying."
  type        = string
  default     = "germanywestcentral"
}

variable "resource_group_name" {
  description = "New resource group; must not be shared with the old VM stack."
  type        = string
  default     = "darsyria-aks-rg"
}

variable "acr_name" {
  description = "Globally unique Azure Container Registry name."
  type        = string
  default     = "darsyriaregistry"

  validation {
    condition     = can(regex("^[a-zA-Z0-9]{5,50}$", var.acr_name))
    error_message = "The ACR name must contain 5-50 alphanumeric characters."
  }
}

variable "aks_name" {
  description = "Name of the AKS cluster."
  type        = string
  default     = "darsyria-aks"
}

variable "node_vm_size" {
  description = "Initial worker node VM size; verify region quota and cost."
  type        = string
  default     = "Standard_D2s_v5"
}

variable "node_count" {
  description = "Initial number of worker nodes; one is for a small non-HA environment."
  type        = number
  default     = 1

  validation {
    condition     = var.node_count >= 1 && floor(var.node_count) == var.node_count
    error_message = "node_count must be a positive integer."
  }
}

variable "github_repository" {
  description = "Repository allowed to authenticate through GitHub OIDC."
  type        = string
  default     = "HikmatGhathe/darsyria-api"
}

variable "github_branch" {
  description = "Only this branch is trusted by the federated credential."
  type        = string
  default     = "HikmatGhathe-patch-1"
}
