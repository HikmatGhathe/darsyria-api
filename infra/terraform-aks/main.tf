# Infrastructure layer: Azure resources, not application containers.
resource "azurerm_resource_group" "darsyria" {
  name     = var.resource_group_name
  location = var.location

  lifecycle {
    prevent_destroy = true
  }
}

# Private image registry (authentication required; public endpoint for hosted CI).
resource "azurerm_container_registry" "darsyria" {
  name                 = var.acr_name
  resource_group_name  = azurerm_resource_group.darsyria.name
  location             = azurerm_resource_group.darsyria.location
  sku                  = "Basic"
  admin_enabled        = false
  role_assignment_mode = "LegacyRegistryPermissions"
}

# Managed Kubernetes control plane and worker node pool.
# AKS manages its own node resource group and network in this initial design.
resource "azurerm_kubernetes_cluster" "darsyria" {
  name                             = var.aks_name
  location                         = azurerm_resource_group.darsyria.location
  resource_group_name              = azurerm_resource_group.darsyria.name
  dns_prefix                       = var.aks_name
  sku_tier                         = "Free"
  role_based_access_control_enabled = true
  local_account_disabled           = true
  private_cluster_enabled          = false

  default_node_pool {
    name       = "system"
    node_count = var.node_count
    vm_size    = var.node_vm_size
  }

  identity {
    type = "SystemAssigned"
  }

  azure_active_directory_role_based_access_control {
    azure_rbac_enabled = true
  }

  network_profile {
    network_plugin      = "azure"
    network_plugin_mode = "overlay"
    load_balancer_sku   = "standard"
  }
}

# AKS kubelet identity may pull images from this registry.
resource "azurerm_role_assignment" "aks_acr_pull" {
  scope                            = azurerm_container_registry.darsyria.id
  role_definition_name             = "AcrPull"
  principal_id                     = azurerm_kubernetes_cluster.darsyria.kubelet_identity[0].object_id
  skip_service_principal_aad_check  = true
}
