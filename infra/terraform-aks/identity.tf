# Separate identity for GitHub Actions, without a permanent client secret.
resource "azurerm_user_assigned_identity" "github" {
  name                = "darsyria-github-actions"
  resource_group_name = azurerm_resource_group.darsyria.name
  location            = azurerm_resource_group.darsyria.location
}

resource "azurerm_federated_identity_credential" "github" {
  name                = "github-deploy"
  resource_group_name = azurerm_resource_group.darsyria.name
  parent_id           = azurerm_user_assigned_identity.github.id
  audience            = ["api://AzureADTokenExchange"]
  issuer              = "https://token.actions.githubusercontent.com"
  subject             = "repo:${var.github_repository}:ref:refs/heads/${var.github_branch}"
}

# CI can publish images, but cannot administer the registry.
resource "azurerm_role_assignment" "github_acr_push" {
  scope                            = azurerm_container_registry.darsyria.id
  role_definition_name             = "AcrPush"
  principal_id                     = azurerm_user_assigned_identity.github.principal_id
  skip_service_principal_aad_check = true
}

# CI can retrieve non-admin cluster credentials.
resource "azurerm_role_assignment" "github_aks_user" {
  scope                            = azurerm_kubernetes_cluster.darsyria.id
  role_definition_name             = "Azure Kubernetes Service Cluster User Role"
  principal_id                     = azurerm_user_assigned_identity.github.principal_id
  skip_service_principal_aad_check = true
}

# Limit Kubernetes deployment permissions to the namespace used by the manifests.
resource "azurerm_role_assignment" "github_aks_writer" {
  scope                            = "${azurerm_kubernetes_cluster.darsyria.id}/namespaces/default"
  role_definition_name             = "Azure Kubernetes Service RBAC Writer"
  principal_id                     = azurerm_user_assigned_identity.github.principal_id
  skip_service_principal_aad_check = true
}
