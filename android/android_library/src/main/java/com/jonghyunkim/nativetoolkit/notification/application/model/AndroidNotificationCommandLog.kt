package com.jonghyunkim.nativetoolkit.notification.application.model

/**
 * Describes [AndroidNotificationCommand] for logs without the texts it shows (title, message, style, buttons).
 *
 * `toString()` is public behavior and stays unchanged, so log sites call this instead.
 */
internal fun AndroidNotificationCommand.logSafeDescription(): String =
    "id: ${content.id}, tag: ${content.tag}, channelId: ${content.channel.id}, titleLength: ${content.title.length}, " +
        "messageLength: ${content.message.length}, style: ${content.style?.javaClass?.simpleName}, " +
        "groupKey: ${content.groupKey}, ongoing: ${content.ongoing}, actionCount: ${platformOptions.actions.size}"
