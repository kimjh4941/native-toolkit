@file:Suppress("DEPRECATION") // The deprecated class names itself.

package com.jonghyunkim.nativetoolkit.dialog

import android.app.AlertDialog
import android.app.Dialog
import android.content.DialogInterface
import android.os.Bundle
import androidx.fragment.app.DialogFragment
import com.jonghyunkim.nativetoolkit.common.domain.CancelReason
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
import com.jonghyunkim.nativetoolkit.common.presentation.UiHost
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogButton
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogValue
import com.jonghyunkim.nativetoolkit.dialog.presentation.FragmentDialogPresenter
import kotlin.toString

/**
 * Internal enumeration describing the dialog variant rendered by [AndroidDialogFragment].
 * Each value maps to a factory overload of `newInstance`.
 */
private enum class DialogType(val value: Int) {
    /** Simple dialog with a single OK button. */
    SIMPLE(0),

    /** Confirm dialog with Yes / No buttons. */
    CONFIRM(1),

    /** Single choice list dialog (radio list) with OK/Cancel. */
    SINGLE_CHOICE(2),

    /** Multi choice list dialog (checkbox list) with OK/Cancel. */
    MULTI_CHOICE(3),

    /** Text input dialog with a single line EditText. */
    TEXT_INPUT(4),

    /** Login dialog with username and password fields. */
    LOGIN(5);

    companion object {
        fun fromInt(value: Int): DialogType = DialogType.entries.find { it.value == value } ?: SIMPLE
    }
}

/**
 * Versatile dialog fragment supporting multiple patterns:
 * 1. Simple (single OK button)
 * 2. Confirm (Yes / No)
 * 3. Single choice list (radio list + OK/Cancel)
 * 4. Multi choice list (checkbox list + OK/Cancel)
 * 5. Text input (single line EditText)
 * 6. Login (username + password form)
 *
 * The specific mode is chosen through the static `newInstance` factory you call.
 * After creation you must set the corresponding listener (e.g. [setDialogListener], [setConfirmDialogListener], etc.) before showing.
 *
 * Basic simple example:
 * ```kotlin
 * AndroidDialogFragment.newInstance(
 *     title = "Notice",
 *     message = "Operation completed"
 * ).apply {
 *     setDialogListener(object : AndroidDialogFragment.DialogListener {
 *         override fun onDialog(dialog: AndroidDialogFragment, buttonText: String?, isSuccessful: Boolean, errorMessage: String?) {
 *             // Handle OK tap
 *         }
 *     })
 * }.show(supportFragmentManager, "AndroidDialogFragment")
 * ```
 * Single choice example:
 * ```kotlin
 * AndroidDialogFragment.newInstance(
 *     title = "Choose Color",
 *     singleChoiceItems = arrayOf("Red","Green","Blue"),
 *     checkedItem = 0
 * ).apply {
 *     setSingleChoiceItemDialogListener(object : AndroidDialogFragment.SingleChoiceItemDialogListener {
 *         override fun onSingleChoiceItemDialog(dialog: AndroidDialogFragment, buttonText: String?, checkedItem: Int?, isSuccessful: Boolean, errorMessage: String?) {
 *             if (buttonText == "OK" && checkedItem != null) {
 *                 // use selected index
 *             }
 *         }
 *     })
 * }.show(supportFragmentManager, "AndroidDialogFragment")
 * ```
 * Login example:
 * ```kotlin
 * AndroidDialogFragment.newInstance(
 *     title = "Sign In",
 *     message = "Enter credentials",
 *     usernameHint = "Username",
 *     passwordHint = "Password"
 * ).apply {
 *     setLoginDialogListener(object : AndroidDialogFragment.LoginDialogListener {
 *         override fun onLoginDialog(dialog: AndroidDialogFragment, buttonText: String?, username: String?, password: String?, isSuccessful: Boolean, errorMessage: String?) {
 *             if (buttonText == "OK") {
 *                 // authenticate
 *             }
 *         }
 *     })
 * }.show(supportFragmentManager, "AndroidDialogFragment")
 * ```
 *
 * Deprecated since 3.0.0: use `AndroidDialogManager.show(request)`, which needs no Activity and reports how each
 * request ended. It still works, and a later major version removes it.
 */
@Deprecated("Use AndroidDialogManager.getInstance(context).show(request)")
public class AndroidDialogFragment : DialogFragment() {
    private var title: String? = null
    private var message: String? = null
    private var buttonText: String? = null
    private var negativeButtonText: String? = null
    private var positiveButtonText: String? = null
    private var singleChoiceItems: Array<String>? = null
    private var checkedItem: Int = 0
    private var multiChoiceItems: Array<String>? = null
    private var checkedItems: BooleanArray? = null
    private var hint: String? = null
    private var usernameHint: String? = null
    private var passwordHint: String? = null
    private var enablePositiveButtonWhenEmpty: Boolean = false
    private var cancelableOnTouchOutside: Boolean = true
    private var cancelable: Boolean = true

    private var textInputEditTextId: Int = android.view.View.NO_ID
    private var usernameEditTextId: Int = android.view.View.NO_ID
    private var passwordEditTextId: Int = android.view.View.NO_ID

    private var dialogListener: DialogListener? = null

    private var confirmListener: ConfirmDialogListener? = null

    private var singleChoiceItemListener: SingleChoiceItemDialogListener? = null

    private var multiChoiceItemListener: MultiChoiceItemDialogListener? = null

    private var textInputListener: TextInputDialogListener? = null

    private var loginListener: LoginDialogListener? = null

    private var dialogType: DialogType = DialogType.SIMPLE

    // Set only when AndroidDialogManager shows this fragment (Kotlin API design 8.8). Everything
    // that depends on it is skipped for fragments created through the public newInstance, whose
    // listener behavior stays unchanged.
    private var requestId: Long = NO_REQUEST_ID
    private val isRequest: Boolean get() = requestId != NO_REQUEST_ID

    public interface DialogListener {
        /** Callback for Simple dialog positive button tap (or cancel event). */
        public fun onDialog(dialog: AndroidDialogFragment, buttonText: String?, isSuccessful: Boolean, errorMessage: String?)
    }

    public interface ConfirmDialogListener {
        /** Callback for Confirm dialog button taps (positive or negative). */
        public fun onConfirmDialog(dialog: AndroidDialogFragment, buttonText: String?, isSuccessful: Boolean, errorMessage: String?)
    }

    public interface SingleChoiceItemDialogListener {
        /** Callback for Single choice dialog. [checkedItem] is provided only when OK pressed. */
        public fun onSingleChoiceItemDialog(dialog: AndroidDialogFragment, buttonText: String?, checkedItem: Int?, isSuccessful: Boolean, errorMessage: String?)
    }

    public interface MultiChoiceItemDialogListener {
        /** Callback for Multi choice dialog. [checkedItems] is provided only when OK pressed. */
        public fun onMultiChoiceItemDialog(dialog: AndroidDialogFragment, buttonText: String?, checkedItems: BooleanArray?, isSuccessful: Boolean, errorMessage: String?)
    }

    public interface TextInputDialogListener {
        /** Callback for Text input dialog. [inputText] is supplied when OK pressed. */
        public fun onTextInputDialog(dialog: AndroidDialogFragment, buttonText: String?, inputText: String?, isSuccessful: Boolean, errorMessage: String?)
    }

    public interface LoginDialogListener {
        /** Callback for Login dialog. [username] & [password] supplied when OK pressed. */
        public fun onLoginDialog(dialog: AndroidDialogFragment, buttonText: String?, username: String?, password: String?, isSuccessful: Boolean, errorMessage: String?)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        NtkLog.d(TAG) { "onCreate" }
        arguments?.let {
            dialogType = DialogType.fromInt(it.getInt(ARG_DIALOG_TYPE, DialogType.SIMPLE.value))
            title = it.getString(ARG_TITLE)
            message = it.getString(ARG_MESSAGE)
            buttonText = it.getString(ARG_BUTTON_TEXT)
            negativeButtonText = it.getString(ARG_NEGATIVE_BUTTON_TEXT)
            positiveButtonText = it.getString(ARG_POSITIVE_BUTTON_TEXT)
            singleChoiceItems = it.getStringArray(ARG_SINGLE_CHOICE_ITEMS)
            checkedItem = it.getInt(ARG_CHECKED_ITEM)
            multiChoiceItems = it.getStringArray(ARG_MULTI_CHOICE_ITEMS)
            checkedItems = it.getBooleanArray(ARG_CHECKED_ITEMS)
            hint = it.getString(ARG_HINT)
            usernameHint = it.getString(ARG_USERNAME_HINT)
            passwordHint = it.getString(ARG_PASSWORD_HINT)
            enablePositiveButtonWhenEmpty = it.getBoolean(ARG_ENABLE_POSITIVE_BUTTON_WHEN_EMPTY)
            cancelableOnTouchOutside = it.getBoolean(ARG_CANCELABLE_ON_TOUCH_OUTSIDE, true)
            cancelable = it.getBoolean(ARG_CANCELABLE, true)
            requestId = it.getLong(ARG_REQUEST_ID, NO_REQUEST_ID)

            NtkLog.d(TAG) { "dialogType: $dialogType" }
            NtkLog.d(TAG) { "title: $title" }
            NtkLog.d(TAG) { "message: $message" }
            NtkLog.d(TAG) { "buttonText: $buttonText" }
            NtkLog.d(TAG) { "negativeButtonText: $negativeButtonText" }
            NtkLog.d(TAG) { "positiveButtonText: $positiveButtonText" }
            NtkLog.d(TAG) { "singleChoiceItems: ${singleChoiceItems?.contentToString()}" }
            NtkLog.d(TAG) { "checkedItem: $checkedItem" }
            NtkLog.d(TAG) { "multiChoiceItems: ${multiChoiceItems?.contentToString()}" }
            NtkLog.d(TAG) { "checkedItems: ${checkedItems?.contentToString()}" }
            NtkLog.d(TAG) { "hint: $hint" }
            NtkLog.d(TAG) { "usernameHint: $usernameHint" }
            NtkLog.d(TAG) { "passwordHint: $passwordHint" }
            NtkLog.d(TAG) { "enablePositiveButtonWhenEmpty: $enablePositiveButtonWhenEmpty" }
            NtkLog.d(TAG) { "cancelableOnTouchOutside: $cancelableOnTouchOutside" }
            NtkLog.d(TAG) { "cancelable: $cancelable" }
            NtkLog.d(TAG) { "requestId: $requestId" }
        }
        if (isRequest) {
            if (savedInstanceState != null) {
                checkedItem = savedInstanceState.getInt(STATE_CHECKED_ITEM, checkedItem)
                savedInstanceState.getBooleanArray(STATE_CHECKED_ITEMS)?.let { checkedItems = it }
            }
            // A fragment restored after the process died has no live request: close it.
            if (!FragmentDialogPresenter.attach(requestId, this)) dismissAllowingStateLoss()
        }
    }

    override fun onCreateDialog(savedInstanceState: Bundle?): Dialog {
        NtkLog.d(TAG) { "onCreateDialog" }
        return activity?.let {
            val builder = AlertDialog.Builder(it)
            builder.apply {
                if (title != null) {
                    setTitle(title)
                }
                if (message != null) {
                    setMessage(message)
                }

                when (dialogType) {
                    DialogType.SIMPLE -> {
                        setPositiveButton(buttonText ?: "OK") { dialog, id ->
                            NtkLog.d(TAG) { "PositiveButton Click" }
                            dialogListener?.onDialog(this@AndroidDialogFragment, buttonText ?: "OK", true, null)
                            report(DialogResult.Button(DialogButton.POSITIVE, buttonText ?: "OK", DialogValue.None))
                        }
                    }

                    DialogType.CONFIRM -> {
                        setNegativeButton(negativeButtonText ?: "No") { dialog, id ->
                            NtkLog.d(TAG) { "NegativeButton Click" }
                            confirmListener?.onConfirmDialog(this@AndroidDialogFragment, negativeButtonText ?: "No", true, null)
                            report(DialogResult.Button(DialogButton.NEGATIVE, negativeButtonText ?: "No", DialogValue.None))
                        }
                        setPositiveButton(positiveButtonText ?: "Yes") { dialog, id ->
                            NtkLog.d(TAG) { "PositiveButton Click" }
                            confirmListener?.onConfirmDialog(this@AndroidDialogFragment, positiveButtonText ?: "Yes", true, null)
                            report(DialogResult.Button(DialogButton.POSITIVE, positiveButtonText ?: "Yes", DialogValue.None))
                        }
                    }

                    DialogType.SINGLE_CHOICE -> {
                        setSingleChoiceItems(singleChoiceItems, checkedItem) { dialog, which ->
                            NtkLog.d(TAG) { "SingleChoiceItem Click: $which" }
                            checkedItem = which
                        }
                        setNegativeButton(negativeButtonText ?: "Cancel") { dialog, id ->
                            NtkLog.d(TAG) { "NegativeButton Click" }
                            singleChoiceItemListener?.onSingleChoiceItemDialog(this@AndroidDialogFragment, negativeButtonText ?: "Cancel", null, true, null)
                            report(DialogResult.Button(DialogButton.NEGATIVE, negativeButtonText ?: "Cancel", DialogValue.None))
                        }
                        setPositiveButton(positiveButtonText ?: "OK") { dialog, id ->
                            NtkLog.d(TAG) { "PositiveButton Click" }
                            singleChoiceItemListener?.onSingleChoiceItemDialog(this@AndroidDialogFragment, positiveButtonText ?: "OK", checkedItem, true, null)
                            report(DialogResult.Button(DialogButton.POSITIVE, positiveButtonText ?: "OK", DialogValue.SingleChoice(checkedItem.takeIf { it >= 0 })))
                        }
                    }

                    DialogType.MULTI_CHOICE -> {
                        setMultiChoiceItems(multiChoiceItems, checkedItems) { dialog, which, isChecked ->
                            NtkLog.d(TAG) { "MultiChoiceItem Click: $which, isChecked: $isChecked" }
                            checkedItems!![which] = isChecked
                        }
                        setNegativeButton(negativeButtonText ?: "Cancel") { dialog, id ->
                            NtkLog.d(TAG) { "NegativeButton Click" }
                            multiChoiceItemListener?.onMultiChoiceItemDialog(this@AndroidDialogFragment, negativeButtonText ?: "Cancel", null, true, null)
                            report(DialogResult.Button(DialogButton.NEGATIVE, negativeButtonText ?: "Cancel", DialogValue.None))
                        }
                        setPositiveButton(positiveButtonText ?: "OK") { dialog, id ->
                            NtkLog.d(TAG) { "PositiveButton Click" }
                            multiChoiceItemListener?.onMultiChoiceItemDialog(this@AndroidDialogFragment, positiveButtonText ?: "OK", checkedItems!!, true, null)
                            report(DialogResult.Button(DialogButton.POSITIVE, positiveButtonText ?: "OK", DialogValue.MultiChoice(checkedItems!!.toList())))
                        }
                    }

                    DialogType.TEXT_INPUT -> {
                        val editText = android.widget.EditText(context)
                        textInputEditTextId = android.view.View.generateViewId() // Generate and save ID
                        editText.id = textInputEditTextId
                        editText.isSingleLine = true
                        editText.hint = hint
                        setView(editText)
                        setNegativeButton(negativeButtonText ?: "Cancel") { dialog, id ->
                            textInputListener?.onTextInputDialog(this@AndroidDialogFragment, negativeButtonText ?: "Cancel", null, true, null)
                            report(DialogResult.Button(DialogButton.NEGATIVE, negativeButtonText ?: "Cancel", DialogValue.None))
                        }
                        setPositiveButton(positiveButtonText ?: "OK") { dialog, id ->
                            NtkLog.d(TAG) { "PositiveButton Click" }
                            val inputText = editText.text.toString()
                            textInputListener?.onTextInputDialog(this@AndroidDialogFragment, positiveButtonText ?: "OK", inputText, true, null)
                            report(DialogResult.Button(DialogButton.POSITIVE, positiveButtonText ?: "OK", DialogValue.Text(inputText)))
                        }
                    }

                    DialogType.LOGIN -> {
                        val layout = android.widget.LinearLayout(context)
                        layout.orientation = android.widget.LinearLayout.VERTICAL

                        val usernameEditText = android.widget.EditText(context)
                        usernameEditTextId = android.view.View.generateViewId() // Generate and save ID
                        usernameEditText.id = usernameEditTextId
                        usernameEditText.imeOptions = android.view.inputmethod.EditorInfo.IME_ACTION_NEXT
                        usernameEditText.inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
                        usernameEditText.isSingleLine = true
                        usernameEditText.hint = usernameHint
                        layout.addView(usernameEditText)

                        val passwordEditText = android.widget.EditText(context)
                        passwordEditTextId = android.view.View.generateViewId() // Generate and save ID
                        passwordEditText.id = passwordEditTextId
                        passwordEditText.imeOptions = android.view.inputmethod.EditorInfo.IME_ACTION_DONE
                        passwordEditText.isSingleLine = true
                        passwordEditText.hint = passwordHint
                        passwordEditText.inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
                        layout.addView(passwordEditText)
                        setView(layout)

                        setNegativeButton(negativeButtonText ?: "Cancel") { dialog, id ->
                            NtkLog.d(TAG) { "NegativeButton Click" }
                            loginListener?.onLoginDialog(this@AndroidDialogFragment, negativeButtonText ?: "Cancel", null, null, true, null)
                            report(DialogResult.Button(DialogButton.NEGATIVE, negativeButtonText ?: "Cancel", DialogValue.None))
                        }
                        setPositiveButton(positiveButtonText ?: "OK") { dialog, id ->
                            NtkLog.d(TAG) { "PositiveButton Click" }
                            val username = usernameEditText.text.toString()
                            val password = passwordEditText.text.toString()
                            loginListener?.onLoginDialog(this@AndroidDialogFragment, positiveButtonText ?: "OK", username, password, true, null)
                            report(DialogResult.Button(DialogButton.POSITIVE, positiveButtonText ?: "OK", DialogValue.Login(username, password)))
                        }
                    }
                }
            }

            val dialog = builder.create()
            // Control positive button enabled state for input/login dialogs
            if (dialogType == DialogType.TEXT_INPUT || dialogType == DialogType.LOGIN) {
                dialog.setOnShowListener {
                    val positiveButton = dialog.getButton(AlertDialog.BUTTON_POSITIVE)
                    positiveButton.isEnabled = enablePositiveButtonWhenEmpty

                    when (dialogType) {
                        DialogType.TEXT_INPUT -> {
                            // Retrieve EditText via stored generated ID
                            val editText = dialog.findViewById<android.widget.EditText>(textInputEditTextId)
                            editText?.addTextChangedListener(object : android.text.TextWatcher {
                                override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
                                override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {}
                                override fun afterTextChanged(s: android.text.Editable?) {
                                    NtkLog.d(TAG) { "afterTextChanged: length: ${s?.length ?: 0}" }
                                    positiveButton.isEnabled = enablePositiveButtonWhenEmpty || !s.isNullOrEmpty()
                                    NtkLog.d(TAG) { "positiveButton.isEnabled: ${positiveButton.isEnabled}" }
                                }
                            })
                        }

                        DialogType.LOGIN -> {
                            // Retrieve both EditTexts via stored generated IDs
                            val usernameEditText = dialog.findViewById<android.widget.EditText>(usernameEditTextId)
                            val passwordEditText = dialog.findViewById<android.widget.EditText>(passwordEditTextId)

                            val textWatcher = object : android.text.TextWatcher {
                                override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
                                override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {}
                                override fun afterTextChanged(s: android.text.Editable?) {
                                    NtkLog.d(TAG) { "afterTextChanged: length: ${s?.length ?: 0}" }
                                    val username = usernameEditText?.text?.toString() ?: ""
                                    val password = passwordEditText?.text?.toString() ?: ""
                                    positiveButton.isEnabled = enablePositiveButtonWhenEmpty || (username.isNotEmpty() && password.isNotEmpty())
                                    NtkLog.d(TAG) { "positiveButton.isEnabled: ${positiveButton.isEnabled}" }
                                }
                            }

                            usernameEditText?.addTextChangedListener(textWatcher)
                            passwordEditText?.addTextChangedListener(textWatcher)
                        }

                        else -> {}
                    }
                }
            }

            dialog.setCanceledOnTouchOutside(cancelableOnTouchOutside)
            isCancelable = cancelable
            return dialog
        } ?: throw IllegalStateException("Activity cannot be null")
    }

    override fun onCancel(dialog: DialogInterface) {
        super.onCancel(dialog)
        NtkLog.d(TAG) { "onCancel" }
        report(DialogResult.Dismissed)
        when (dialogType) {
            DialogType.SIMPLE -> {
                dialogListener?.onDialog(this, "Cancel", true, "")
            }
            DialogType.CONFIRM -> {
                confirmListener?.onConfirmDialog(this, "Cancel", true, "")
            }
            DialogType.SINGLE_CHOICE -> {
                singleChoiceItemListener?.onSingleChoiceItemDialog(this, "Cancel", checkedItem, true, "")
            }
            DialogType.MULTI_CHOICE -> {
                multiChoiceItemListener?.onMultiChoiceItemDialog(this, "Cancel", checkedItems ?: BooleanArray(0), true, "")
            }
            DialogType.TEXT_INPUT -> {
                textInputListener?.onTextInputDialog(this, "Cancel", "", true, "")
            }
            DialogType.LOGIN -> {
                loginListener?.onLoginDialog(this, "Cancel", "", "", true, "")
            }
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        NtkLog.d(TAG) { "[onSaveInstanceState] outState: $outState" }
        super.onSaveInstanceState(outState)
        if (isRequest) {
            outState.putInt(STATE_CHECKED_ITEM, checkedItem)
            checkedItems?.let { outState.putBooleanArray(STATE_CHECKED_ITEMS, it) }
        }
    }

    override fun onDestroy() {
        NtkLog.d(TAG) { "[onDestroy]" }
        val hostActivity = activity
        super.onDestroy()
        // A configuration change recreates this fragment with the same request ID, so only a
        // destroy for good ends the request (exactly once through the gate).
        if (isRequest && hostActivity?.isChangingConfigurations != true) {
            report(DialogResult.Canceled(CancelReason.HOST_DESTROYED))
            FragmentDialogPresenter.detach(requestId, this)
            UiHost.onLibraryFragmentGone(hostActivity)
        }
    }

    private fun report(result: DialogResult) {
        if (isRequest) FragmentDialogPresenter.complete(requestId, result)
    }

    /** Assign listener for Simple dialog variant. */
    public fun setDialogListener(listener: DialogListener) {
        NtkLog.d(TAG) { "setDialogListener" }
        this.dialogListener = listener
    }

    /** Assign listener for Confirm dialog variant. */
    public fun setConfirmDialogListener(listener: ConfirmDialogListener) {
        NtkLog.d(TAG) { "setConfirmDialogListener" }
        this.confirmListener = listener
    }

    /** Assign listener for Single choice dialog variant. */
    public fun setSingleChoiceItemDialogListener(listener: SingleChoiceItemDialogListener) {
        NtkLog.d(TAG) { "setSingleChoiceItemDialogListener" }
        this.singleChoiceItemListener = listener
    }

    /** Assign listener for Multi choice dialog variant. */
    public fun setMultiChoiceItemDialogListener(listener: MultiChoiceItemDialogListener) {
        NtkLog.d(TAG) { "setMultiChoiceItemDialogListener" }
        this.multiChoiceItemListener = listener
    }

    /** Assign listener for Text input dialog variant. */
    public fun setTextInputDialogListener(listener: TextInputDialogListener) {
        NtkLog.d(TAG) { "setTextInputDialogListener" }
        this.textInputListener = listener
    }

    /** Assign listener for Login dialog variant. */
    public fun setLoginDialogListener(listener: LoginDialogListener) {
        NtkLog.d(TAG) { "setLoginDialogListener" }
        this.loginListener = listener
    }

    public companion object {
        private const val TAG = "com.jonghyunkim.nativetoolkit.dialog.AndroidDialogFragment"

        private const val ARG_TITLE = "title"
        private const val ARG_MESSAGE = "message"
        private const val ARG_BUTTON_TEXT = "button_text"
        private const val ARG_NEGATIVE_BUTTON_TEXT = "negative_button_text"
        private const val ARG_POSITIVE_BUTTON_TEXT = "positive_button_text"
        private const val ARG_SINGLE_CHOICE_ITEMS = "single_choice_items"
        private const val ARG_MULTI_CHOICE_ITEMS = "multi_choice_items"
        private const val ARG_CHECKED_ITEMS = "checked_items"
        private const val ARG_CHECKED_ITEM = "checked_item"
        private const val ARG_ENABLE_POSITIVE_BUTTON_WHEN_EMPTY = "enable_positive_button_when_empty"
        private const val ARG_HINT = "hint"
        private const val ARG_USERNAME_HINT = "username_hint"
        private const val ARG_PASSWORD_HINT = "password_hint"
        private const val ARG_DIALOG_TYPE = "dialog_type"
        private const val ARG_CANCELABLE_ON_TOUCH_OUTSIDE = "cancelable_on_touch_outside"
        private const val ARG_CANCELABLE = "cancelable"
        private const val ARG_REQUEST_ID = "request_id"
        private const val STATE_CHECKED_ITEM = "state_checked_item"
        private const val STATE_CHECKED_ITEMS = "state_checked_items"
        private const val NO_REQUEST_ID = -1L

        /**
         * Creates a fragment for a request of AndroidDialogManager (Kotlin API design 8.8).
         *
         * @param requestId The request ID.
         * @param request The dialog.
         */
        internal fun newRequestInstance(requestId: Long, request: DialogRequest): AndroidDialogFragment {
            NtkLog.d(TAG) { "[newRequestInstance] requestId: $requestId, request: $request" }
            val fragment = when (request) {
                is DialogRequest.Alert -> newInstance(
                    request.title, request.message, request.buttonText,
                    request.options.cancelableOnTouchOutside, request.options.cancelable
                )
                is DialogRequest.Confirm -> newInstance(
                    request.title, request.message, request.negativeText, request.positiveText,
                    request.options.cancelableOnTouchOutside, request.options.cancelable
                )
                is DialogRequest.SingleChoice -> newInstance(
                    request.title, request.items.toTypedArray(), request.checkedIndex ?: -1,
                    request.negativeText, request.positiveText,
                    request.options.cancelableOnTouchOutside, request.options.cancelable
                )
                is DialogRequest.MultiChoice -> newInstance(
                    request.title, request.items.toTypedArray(), request.checked.toBooleanArray(),
                    request.negativeText, request.positiveText,
                    request.options.cancelableOnTouchOutside, request.options.cancelable
                )
                is DialogRequest.TextInput -> newInstance(
                    request.title, request.message, request.hint, request.negativeText,
                    request.positiveText, request.enablePositiveWhenEmpty,
                    request.options.cancelableOnTouchOutside, request.options.cancelable
                )
                is DialogRequest.Login -> newInstance(
                    request.title, request.message, request.usernameHint, request.passwordHint,
                    request.negativeText, request.positiveText, request.enablePositiveWhenEmpty,
                    request.options.cancelableOnTouchOutside, request.options.cancelable
                )
            }
            fragment.requireArguments().putLong(ARG_REQUEST_ID, requestId)
            return fragment
        }

        /**
         * Create a Simple dialog with a single positive button.
         * @param title Dialog title.
         * @param message Body message.
         * @param buttonText Text for the positive button (default: OK).
         * @param cancelableOnTouchOutside If true tapping outside dismisses.
         * @param cancelable If true back press / outside allowed.
         */
        /** Create a Simple dialog (single positive button). */
        public fun newInstance(title: String,
                        message: String,
                        buttonText: String? = "OK",
                        cancelableOnTouchOutside: Boolean = true,
                        cancelable: Boolean = true): AndroidDialogFragment =
            AndroidDialogFragment().apply {
                NtkLog.d(TAG) { "newInstance" }
                arguments = Bundle().apply {
                    putInt(ARG_DIALOG_TYPE, DialogType.SIMPLE.value)
                    putString(ARG_TITLE, title)
                    putString(ARG_MESSAGE, message)
                    putString(ARG_BUTTON_TEXT, buttonText)
                    putBoolean(ARG_CANCELABLE_ON_TOUCH_OUTSIDE, cancelableOnTouchOutside)
                    putBoolean(ARG_CANCELABLE, cancelable)
                }
            }

        /**
         * Create a Confirm dialog with negative / positive buttons.
         * Typical usage:
         * ```kotlin
         * AndroidDialogFragment.newInstance("Delete File", "Are you sure?",
         *     negativeButtonText = "No", positiveButtonText = "Yes")
         * ```
         */
        /** Create a Confirm dialog (negative & positive buttons). */
        public fun newInstance(title: String,
                        message: String,
                        negativeButtonText: String? = "No",
                        positiveButtonText: String? = "Yes",
                        cancelableOnTouchOutside: Boolean = true,
                        cancelable: Boolean = true): AndroidDialogFragment =
            AndroidDialogFragment().apply {
                NtkLog.d(TAG) { "newInstance" }
                arguments = Bundle().apply {
                    putInt(ARG_DIALOG_TYPE, DialogType.CONFIRM.value)
                    putString(ARG_TITLE, title)
                    putString(ARG_MESSAGE, message)
                    putString(ARG_NEGATIVE_BUTTON_TEXT, negativeButtonText)
                    putString(ARG_POSITIVE_BUTTON_TEXT, positiveButtonText)
                    putBoolean(ARG_CANCELABLE_ON_TOUCH_OUTSIDE, cancelableOnTouchOutside)
                    putBoolean(ARG_CANCELABLE, cancelable)
                }
            }

        /**
         * Create a Single choice list dialog (radio).
         * @param singleChoiceItems Items to display.
         * @param checkedItem Initially selected index.
         */
        /** Create a Single choice (radio list) dialog. */
        public fun newInstance(title: String,
                        singleChoiceItems: Array<String>,
                        checkedItem: Int = 0,
                        negativeButtonText: String? = "Cancel",
                        positiveButtonText: String? = "OK",
                        cancelableOnTouchOutside: Boolean = true,
                        cancelable: Boolean = true): AndroidDialogFragment =
            AndroidDialogFragment().apply {
                NtkLog.d(TAG) { "newInstance" }
                arguments = Bundle().apply {
                    putInt(ARG_DIALOG_TYPE, DialogType.SINGLE_CHOICE.value)
                    putString(ARG_TITLE, title)
                    putStringArray(ARG_SINGLE_CHOICE_ITEMS, singleChoiceItems)
                    putInt(ARG_CHECKED_ITEM, checkedItem)
                    putString(ARG_NEGATIVE_BUTTON_TEXT, negativeButtonText)
                    putString(ARG_POSITIVE_BUTTON_TEXT, positiveButtonText)
                    putBoolean(ARG_CANCELABLE_ON_TOUCH_OUTSIDE, cancelableOnTouchOutside)
                    putBoolean(ARG_CANCELABLE, cancelable)
                }
            }

        /**
         * Create a Multi choice list dialog (checkboxes).
         * @param multiChoiceItems Items to display.
         * @param checkedItems Boolean array initial states (length must match items).
         */
        /** Create a Multi choice (checkbox list) dialog. */
        public fun newInstance(title: String,
                        multiChoiceItems: Array<String>,
                        checkedItems: BooleanArray,
                        negativeButtonText: String? = "Cancel",
                        positiveButtonText: String? = "OK",
                        cancelableOnTouchOutside: Boolean = true,
                        cancelable: Boolean = true): AndroidDialogFragment =
            AndroidDialogFragment().apply {
                NtkLog.d(TAG) { "newInstance" }
                arguments = Bundle().apply {
                    putInt(ARG_DIALOG_TYPE, DialogType.MULTI_CHOICE.value)
                    putString(ARG_TITLE, title)
                    putStringArray(ARG_MULTI_CHOICE_ITEMS, multiChoiceItems)
                    putBooleanArray(ARG_CHECKED_ITEMS, checkedItems)
                    putString(ARG_NEGATIVE_BUTTON_TEXT, negativeButtonText)
                    putString(ARG_POSITIVE_BUTTON_TEXT, positiveButtonText)
                    putBoolean(ARG_CANCELABLE_ON_TOUCH_OUTSIDE, cancelableOnTouchOutside)
                    putBoolean(ARG_CANCELABLE, cancelable)
                }
            }

        /**
         * Create a Text input dialog.
         * @param hint Hint text for the EditText.
         * @param enablePositiveButtonWhenEmpty If false OK disabled until non-empty.
         */
        /** Create a Text input dialog. */
        public fun newInstance(title: String,
                        message: String,
                        hint: String? = "",
                        negativeButtonText: String? = "Cancel",
                        positiveButtonText: String? = "OK",
                        enablePositiveButtonWhenEmpty: Boolean = false,
                        cancelableOnTouchOutside: Boolean = true,
                        cancelable: Boolean = true): AndroidDialogFragment =
            AndroidDialogFragment().apply {
                NtkLog.d(TAG) { "newInstance" }
                arguments = Bundle().apply {
                    putInt(ARG_DIALOG_TYPE, DialogType.TEXT_INPUT.value)
                    putString(ARG_TITLE, title)
                    putString(ARG_MESSAGE, message)
                    putString(ARG_HINT, hint)
                    putString(ARG_NEGATIVE_BUTTON_TEXT, negativeButtonText)
                    putString(ARG_POSITIVE_BUTTON_TEXT, positiveButtonText)
                    putBoolean(ARG_ENABLE_POSITIVE_BUTTON_WHEN_EMPTY, enablePositiveButtonWhenEmpty)
                    putBoolean(ARG_CANCELABLE_ON_TOUCH_OUTSIDE, cancelableOnTouchOutside)
                    putBoolean(ARG_CANCELABLE, cancelable)
                }
            }

        /**
         * Create a Login dialog containing username & password fields.
         * @param usernameHint Hint for username field.
         * @param passwordHint Hint for password field.
         * @param enablePositiveButtonWhenEmpty If false OK disabled until both fields non-empty.
         */
        /** Create a Login dialog (username & password). */
        public fun newInstance(title: String,
                        message: String,
                        usernameHint: String? = "Username",
                        passwordHint: String? = "Password",
                        negativeButtonText: String? = "Cancel",
                        positiveButtonText: String? = "Login",
                        enablePositiveButtonWhenEmpty: Boolean = false,
                        cancelableOnTouchOutside: Boolean = true,
                        cancelable: Boolean = true): AndroidDialogFragment =
            AndroidDialogFragment().apply {
                NtkLog.d(TAG) { "newInstance" }
                arguments = Bundle().apply {
                    putInt(ARG_DIALOG_TYPE, DialogType.LOGIN.value)
                    putString(ARG_TITLE, title)
                    putString(ARG_MESSAGE, message)
                    putString(ARG_USERNAME_HINT, usernameHint)
                    putString(ARG_PASSWORD_HINT, passwordHint)
                    putString(ARG_NEGATIVE_BUTTON_TEXT, negativeButtonText)
                    putString(ARG_POSITIVE_BUTTON_TEXT, positiveButtonText)
                    putBoolean(ARG_ENABLE_POSITIVE_BUTTON_WHEN_EMPTY, enablePositiveButtonWhenEmpty)
                    putBoolean(ARG_CANCELABLE_ON_TOUCH_OUTSIDE, cancelableOnTouchOutside)
                    putBoolean(ARG_CANCELABLE, cancelable)
                }
            }
    }
}
