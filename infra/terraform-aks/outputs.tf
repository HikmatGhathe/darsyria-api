output "resource_group_name" {
  value = azurerm_resource_group.darsyria.name
}

output "acr_name" {
  value = azurerm_container_registry.darsyria.name
}

output "acr_login_server" {
  value = azurerm_container_registry.darsyria.login_server
}

output "aks_name" {
  value = azurerm_kubernetes_cluster.darsyria.name
}

output "azure_client_id" {
  description = "Set GitHub AZURE_CLIENT_ID to this managed identity client ID."
  value       = azurerm_user_assigned_identity.github.client_id
}

output "azure_tenant_id" {
  description = "Set GitHub AZURE_TENANT_ID to this tenant ID."
  value       = azurerm_user_assigned_identity.github.tenant_id
}

output "azure_subscription_id" {
  description = "Set GitHub AZURE_SUBSCRIPTION_ID to this subscription ID."
  value       = var.subscription_id
}
