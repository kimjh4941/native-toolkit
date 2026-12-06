//
//  ShareEntry.swift
//  MacLibraryCApi
//

// The entry points of Share.h (C ABI design part 2, 5.1, 8.1 OP-42 and OP-43, 8.2). Only @c @implementation functions;
// what they do is in ShareReceiver.swift, ShareMapping.swift and ShareHandles.swift.

@c @implementation
public func ntk_share_content_async(_ request: UnsafePointer<ntk_share_request>?, _ callback: ntk_share_result_fn?,
                                    _ userData: UnsafeMutableRawPointer?, _ release: ntk_release_fn?) -> ntk_share_error {
    ShareReceiver.share(request, callback, userData, release)
}

@c @implementation
public func ntk_share_with_service_async(_ serviceName: UnsafePointer<CChar>?, _ request: UnsafePointer<ntk_share_service_request>?,
                                         _ callback: ntk_share_result_fn?, _ userData: UnsafeMutableRawPointer?,
                                         _ release: ntk_release_fn?) -> ntk_share_error {
    ShareReceiver.shareWithService(serviceName, request, callback, userData, release)
}

@c @implementation
public func ntk_share_result_completed(_ result: OpaquePointer?) -> Int32 {
    ShareHandles.completed(result)
}

@c @implementation
public func ntk_share_result_service_name(_ result: OpaquePointer?, _ outSize: UnsafeMutablePointer<Int>?) -> UnsafePointer<CChar>? {
    ShareHandles.serviceName(result, outSize)
}

@c @implementation
public func ntk_share_result_free(_ result: OpaquePointer?) {
    Handle.free(result)
}
