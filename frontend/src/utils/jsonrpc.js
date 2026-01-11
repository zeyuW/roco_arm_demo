let idCounter = 1

export function createJSONRPC(method, params) {
  return {
    jsonrpc: "2.0",
    method,
    params,
    id: idCounter++
  }
}
