package com.jonghyunkim.nativetoolkit.kotlinconsumer;

import android.content.Context;
import com.jonghyunkim.nativetoolkit.clipboard.application.usecase.ClipboardUseCases;
import com.jonghyunkim.nativetoolkit.clipboard.data.repository.ClipboardUseCasesKt;
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent;
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogFragment;
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand;
import com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundNotifications;

/** The same from Java, which sees the bytecode and not the Kotlin metadata. Compiling is the check. */
@SuppressWarnings("deprecation")
final class Uses1xFromJava {
    private Uses1xFromJava() {}

    static AndroidDialogFragment touch(Context context, AndroidNotificationCommand command) {
        ClipboardUseCases clipboard = ClipboardUseCasesKt.ClipboardUseCases(context);
        clipboard.getClear().invoke();
        ProgressForegroundNotifications.INSTANCE.start(context, command);
        AndroidDialogFragment fragment = new AndroidDialogFragment();
        fragment.setDialogListener((dialog, buttonText, isSuccessful, errorMessage) -> {});
        return fragment;
    }
}
