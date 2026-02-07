// Deploy only the chat-history container into an existing Cosmos DB account and database.
// Used by create-cosmos-for-local.ps1. Partition key must be composite: /entra_oid, /session_id (MultiHash).

param cosmosAccountName string
param databaseName string = 'chat-database'
param containerName string = 'chat-history-v2'
param throughput int = 400  // 0 for serverless (omit options.throughput)

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-05-15' existing = {
  name: cosmosAccountName
}

resource database 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2024-05-15' existing = {
  name: databaseName
  parent: cosmosAccount
}

resource container 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-05-15' = {
  parent: database
  name: containerName
  properties: {
    resource: {
      id: containerName
      partitionKey: {
        kind: 'MultiHash'
        paths: [
          '/entra_oid'
          '/session_id'
        ]
        version: 2
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          { path: '/entra_oid/?' }
          { path: '/session_id/?' }
          { path: '/timestamp/?' }
          { path: '/type/?' }
        ]
        excludedPaths: [
          { path: '/*' }
        ]
      }
    }
    options: throughput > 0 ? { throughput: throughput } : null
  }
}
