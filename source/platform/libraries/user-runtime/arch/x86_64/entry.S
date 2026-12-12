// SysV entry into the compiled Omega Program export. The kernel supplies a
// 16-byte-aligned stack with no return address. No Rust startup or allocator.
.intel_syntax noprefix
.section .text._start,"ax",@progbits
.global _start
.equ CATHEDRAL_MAP_CACHE_BASE, 0x0000008000307800
.equ CATHEDRAL_MAP_CACHE_MASK, 63

_start:
    xor ebp, ebp
    cld
    // Reserve the top 2048 bytes of the initial stack [USER_STACK_TOP - 2048 .. USER_STACK_TOP)
    // for a 64-slot direct-mapped per-task handle mapping cache (32 bytes/slot:
    // handle, kind, base_va, total_bytes). Preserve rdi/rsi and rsp % 16.
    sub rsp, 2048
    mov rax, CATHEDRAL_MAP_CACHE_BASE
    mov ecx, 256
.Lzero_map_cache:
    mov qword ptr [rax + rcx*8 - 8], 0
    dec ecx
    jnz .Lzero_map_cache
    lea rdx, [rip + cathedral_kernel_gate]
    call omega_app_step
    mov rdi, rax
    mov eax, 2                       // EXIT
    int 0x80
    ud2

.section .rodata.cathedral_kernel_gate,"a",@progbits
.balign 8
cathedral_kernel_gate:
    .quad cathedral_yield
    .quad cathedral_environment
    .quad cathedral_channel
    .quad cathedral_send
    .quad cathedral_receive
    .quad cathedral_close
    .quad cathedral_write
    .quad cathedral_clock
    .quad cathedral_clock_read
    .quad cathedral_wait
    .quad cathedral_memory_allocate
    .quad cathedral_memory_share
    .quad cathedral_memory_release
    .quad cathedral_shared_read
    .quad cathedral_shared_write
    .quad cathedral_shared_send
    .quad cathedral_shared_receive
    .quad cathedral_notify_create
    .quad cathedral_notify_drop
    .quad cathedral_notify_signal
    .quad cathedral_notify_wait
    .quad cathedral_notify_control
    .quad cathedral_notify_send
    .quad cathedral_notify_receive
    .quad cathedral_bootstrap
    .quad cathedral_endpoint_receive
    .quad cathedral_object_create
    .quad cathedral_object_send
    .quad cathedral_object_receive
    .quad cathedral_object_read
    .quad cathedral_private_write
    .quad cathedral_object_freeze
    .quad cathedral_wait_many
    .quad cathedral_launch_at
    .quad cathedral_launch_port
    .quad cathedral_task_connect
    .quad cathedral_spawn_tree
    .quad cathedral_task_cancel
    .quad cathedral_task_wait
    .quad cathedral_endpoint_send
    .quad cathedral_resource_budget
    .quad cathedral_notification_budget
    .quad cathedral_image_at
    .quad cathedral_image_from_object
    .quad cathedral_image_release
    .quad cathedral_task_reserve
    .quad cathedral_task_release
    .quad cathedral_pool_assign
    .quad cathedral_image_allow
    .quad cathedral_cpu_assign
    .quad cathedral_physical_assign
    .quad cathedral_resource_assign
    .quad cathedral_link_handle
    .quad cathedral_link_connect
    .quad cathedral_resource_grow
    .quad cathedral_physical_budget
    .quad cathedral_pool_available
    .quad cathedral_clock_stamp
    .quad cathedral_spawn_begin
    .quad cathedral_spawn_result
    .quad cathedral_task_cancel_begin
    .quad cathedral_task_try_wait
    .quad cathedral_keyboard_read
    .quad cathedral_keyboard_write
    .quad cathedral_keyboard_read_until
    .quad cathedral_input_virtual_pointer
    .quad cathedral_display_info
    .quad cathedral_display_write_row
    .quad cathedral_display_read_pixel
    .quad cathedral_disk_register_read
    .quad cathedral_disk_register_write
    .quad cathedral_disk_transfer
    .quad cathedral_write_bytes
    .quad cathedral_memory_pages
    .quad cathedral_memory_map_object
    .quad cathedral_object_read_pixels
    .quad cathedral_legacy_shared_accept
    .quad cathedral_legacy_shared_read_bytes
    .quad cathedral_object_read_bytes
    .quad cathedral_private_write_bytes
    .quad cathedral_ipc_budget
    .quad cathedral_task_executable
    .quad cathedral_legacy_shared_seal
    .quad cathedral_ipc_wait_many
    .quad cathedral_physical_budget_probe
    .quad cathedral_task_reserve_probe
    .quad cathedral_task_spawn
    .quad cathedral_task_port
    .quad cathedral_task_wait_until
    .quad cathedral_display_probe
    .quad cathedral_device_op
    .quad cathedral_device_event_probe
    .quad cathedral_ipc_revoke
    .quad cathedral_ipc_receive_until
    .quad cathedral_ipc_probe
    .quad cathedral_memory_allocate_raw
    .quad cathedral_memory_address
    .quad cathedral_memory_raw_fill
    .quad cathedral_memory_raw_check
    .quad cathedral_memory_fault_probe
    .quad cathedral_memory_copyout_probe
    .quad cathedral_cpu_read
    .quad cathedral_task_spawn_with
    .quad cathedral_supervision_probe
    .quad cathedral_spin_forever
    .quad cathedral_memory_unmap_object
    .quad cathedral_memory_receive_bad_copyout
    .quad cathedral_endpoint_try_receive
    .quad cathedral_object_try_receive
    .quad cathedral_notify_try_receive
    .quad cathedral_simd_spin_probe
    .quad cathedral_notify_signal_all
    .quad cathedral_notify_signal_wait
    .quad cathedral_memory_map_shared
    .quad cathedral_channels_probe
    .quad cathedral_legacy_spawn_tree
    .quad cathedral_matrix_install
    .quad cathedral_matrix_connector
    .quad cathedral_task_suspend
    .quad cathedral_task_resume

.section .text.cathedral_kernel_gate,"ax",@progbits
cathedral_yield:
    mov eax, 1                       // YIELD
    xor edi, edi
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_bootstrap:
    mov eax, 3                       // IPC_HANDLE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_close:
    mov eax, 35                      // IPC_CLOSE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_clock:
    mov eax, 15                      // CLOCK_HANDLE
    xor edi, edi
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

// Stage exactly one borrowed 64-byte array into page-contained scratch. The
// pointer never escapes this call. Read-only inputs are never written back.
// r8 = handle, r9 = length; preserve SysV callee-saved registers and the original
// stack even if 64-byte alignment consumes another 63 bytes.
.macro stage_buffer
    push rbp
    mov rbp, rsp
    push r12
    sub rsp, 128
    and rsp, -64
    mov r12, rdi
    mov rsi, rdi
    mov rdi, rsp
    mov ecx, 8
    rep movsq
.endm
.macro finish_buffer output
    .if \output
        mov rsi, rsp
        mov rdi, r12
        mov ecx, 8
        rep movsq
    .endif
    mov r12, qword ptr [rbp - 8]
    mov rsp, rbp
    pop rbp
    ret
.endm

cathedral_environment:
    stage_buffer
    mov eax, 39                      // TASK_ENVIRONMENT
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    int 0x80
    finish_buffer 1

cathedral_channel:
    stage_buffer
    mov eax, 34                      // IPC_CREATE
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    int 0x80
    finish_buffer 1

cathedral_send:
    mov r8, rdi
    mov r9, rdx
    mov rdi, rsi
    stage_buffer
    mov eax, 4                       // IPC_SEND
    mov rdi, r8
    mov rsi, rsp
    mov rdx, r9
    int 0x80
    finish_buffer 0

cathedral_receive:
    mov r8, rdi
    mov rdi, rsi
    stage_buffer
    mov eax, 5                       // IPC_RECEIVE
    mov rdi, r8
    mov rsi, rsp
    mov edx, 64
    int 0x80
    finish_buffer 1

cathedral_write:
    mov r9, rsi
    stage_buffer
    xor eax, eax                     // WRITE
    mov rdi, rsp
    mov rsi, r9
    xor edx, edx
    int 0x80
    finish_buffer 0

cathedral_clock_stamp:
    mov r8, rdi
    mov rdi, rsi
    stage_buffer
    mov eax, 12                      // CLOCK_READ: caller-scoped trace stamp
    mov rdi, r8
    mov rsi, rsp
    mov edx, 24
    int 0x80
    finish_buffer 1

cathedral_clock_read:
    mov r8, rdi
    mov rdi, rsi
    stage_buffer
    mov eax, 12                      // CLOCK_READ
    mov rdi, r8
    mov rsi, rsp
    mov edx, 8
    int 0x80
    finish_buffer 1

cathedral_wait:
    mov r8, rsi
    mov r9, rdx
    stage_buffer
    mov eax, 68                      // EVENT_WAIT
    mov rdi, rsp
    mov rsi, r8
    mov rdx, r9
    int 0x80
    finish_buffer 0

cathedral_memory_allocate:
    mov eax, 27                      // MEMORY_ALLOCATE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
// Per-task direct-mapped handle mapping cache stored at CATHEDRAL_MAP_CACHE_BASE
// (64 slots x 32 bytes: [0]=handle, [8]=kind, [16]=base_va, [24]=total_bytes).
// Kinds: 1 = shared_read, 2 = shared_write (also valid for shared_read),
//        3 = sealed object read, 4 = private writable allocation.
// Every local state transition (share/release/freeze/seal/unmap) invalidates the
// matching handle slot, and the single execution lane prevents concurrent transitions.
.macro map_cache_invalidate_rdi
    test rdi, rdi
    jz .Lmc_inv_done\@
    mov rcx, rdi
    and rcx, CATHEDRAL_MAP_CACHE_MASK
    shl rcx, 5
    mov rdx, CATHEDRAL_MAP_CACHE_BASE
    add rcx, rdx
    cmp qword ptr [rcx], rdi
    jne .Lmc_inv_done\@
    mov qword ptr [rcx], 0
.Lmc_inv_done\@:
.endm

.macro map_cache_store_r8 kind
    test r8, r8
    jz .Lmc_st_done\@
    mov rsi, r8
    and rsi, CATHEDRAL_MAP_CACHE_MASK
    shl rsi, 5
    mov rdi, CATHEDRAL_MAP_CACHE_BASE
    add rsi, rdi
    mov qword ptr [rsi + 16], rax
    mov qword ptr [rsi + 24], rdx
    mov qword ptr [rsi + 8], \kind
    mov qword ptr [rsi], r8
.Lmc_st_done\@:
.endm

cathedral_memory_share:
    map_cache_invalidate_rdi
    mov eax, 82                      // MEMORY_SHARE_MUTABLE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_memory_release:
    map_cache_invalidate_rdi
    mov eax, 29                      // MEMORY_RELEASE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

// Borrow only the private destination/source array, never the shared mapping.
// Authenticate the current handle and full word span via the kernel on cache
// miss and serve subsequent accesses to the same live mapping from the per-task
// cache, invalidated on every local share/release/freeze/seal/unmap.
.macro shared_words write, sealed=0
    mov r8, rdi                     // local memory authority
    mov r9, rsi                     // first word
    mov r10, rdx                    // borrowed private array
    mov r11, rcx                    // word count
    test r11, r11
    jz .Linvalid\@
    cmp r11, 8
    ja .Linvalid\@
    test r8, r8
    jz .Lslow\@
    mov rsi, r8
    and rsi, CATHEDRAL_MAP_CACHE_MASK
    shl rsi, 5
    mov rdx, CATHEDRAL_MAP_CACHE_BASE
    add rsi, rdx
    cmp qword ptr [rsi], r8
    jne .Lslow\@
    mov rax, qword ptr [rsi + 8]
    .if \sealed
        cmp rax, 3
        jne .Lslow\@
    .elseif \write
        cmp rax, 2
        jne .Lslow\@
    .else
        cmp rax, 1
        je .Lhit\@
        cmp rax, 2
        jne .Lslow\@
    .endif
.Lhit\@:
    mov rax, qword ptr [rsi + 24]    // total_bytes
    shr rax, 3                       // total_words
    mov rcx, r9
    add rcx, r11
    jc .Linvalid\@
    cmp rcx, rax
    ja .Linvalid\@
    mov rax, qword ptr [rsi + 16]    // base_va
    jmp .Lcopy\@
.Lslow\@:
    .if \write
        // Only an owner can return BUSY (already shared OR frozen). MAP_SHARED
        // below additionally rejects frozen objects. A reader returns DENIED.
        mov rdi, r8
        map_cache_invalidate_rdi
        mov eax, 82                  // MEMORY_SHARE_MUTABLE
        xor esi, esi
        xor edx, edx
        int 0x80
        test rax, rax
        jz .Lowner\@
        cmp rax, -16
        jne .Ldone\@
    .Lowner\@:
    .endif
    mov eax, 32                      // MEMORY_PAGES
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    int 0x80
    test rax, rax
    js .Ldone\@
    cmp rax, 512
    ja .Linvalid\@
    shl rax, 12                      // total_bytes = pages * 4096
    mov rdx, rax
    shr rax, 3                       // total_words = pages * 512
    mov rcx, r9
    add rcx, r11
    jc .Linvalid\@
    cmp rcx, rax
    ja .Linvalid\@
    push rdx                         // preserve total_bytes across int 0x80
    .if \sealed
        mov eax, 60                  // MEMORY_MAP_OBJECT
    .else
        mov eax, 83                  // MEMORY_MAP_SHARED
    .endif
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    int 0x80
    pop rdx
    test rax, rax
    js .Ldone\@
    .if \sealed
        map_cache_store_r8 3
    .elseif \write
        map_cache_store_r8 2
    .else
        map_cache_store_r8 1
    .endif
.Lcopy\@:
    lea rax, [rax + r9*8]
    xor ecx, ecx
.Lword\@:
    .if \write
        mov rdx, qword ptr [r10 + rcx*8]
        mov qword ptr [rax + rcx*8], rdx
    .else
        mov rdx, qword ptr [rax + rcx*8]
        mov qword ptr [r10 + rcx*8], rdx
    .endif
    inc rcx
    cmp rcx, r11
    jne .Lword\@
    // Aligned x86 MOV gives word atomicity and acquire/release ordering.
    // No atomic multiword snapshot is promised; the protocol checks publication.
    xor eax, eax
    ret
.Linvalid\@:
    mov rax, -22
.Ldone\@:
    ret
.endm
cathedral_shared_read:
    shared_words 0
cathedral_shared_write:
    shared_words 1
cathedral_object_read:
    shared_words 0, 1

// Typed handoffs use length + handle + 64 payload bytes. An aligned 128-byte
// scratch keeps the entire 80-byte packet within one page, including its tail.
.macro stage_packet
    push rbp
    mov rbp, rsp
    push r12
    sub rsp, 256
    and rsp, -128
    mov r12, rsi
    mov r8, rdi
    mov rdi, rsp
    mov ecx, 10
    rep movsq
.endm
.macro finish_packet output
    .if \output
        mov rsi, rsp
        mov rdi, r12
        mov ecx, 10
        rep movsq
    .endif
    mov r12, qword ptr [rbp - 8]
    mov rsp, rbp
    pop rbp
    ret
.endm
cathedral_shared_send:
    stage_packet
    mov eax, 84                      // IPC_SEND_SHARED
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 0
cathedral_shared_receive:
    stage_packet
    mov eax, 85                      // IPC_RECEIVE_SHARED
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 1

cathedral_notify_create:
    stage_buffer
    mov eax, 73                      // NOTIFY_CREATE
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    int 0x80
    finish_buffer 1
cathedral_notify_drop:
    mov eax, 74                      // NOTIFY_DROP
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_notify_signal:
    mov eax, 75                      // NOTIFY_SIGNAL
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_notify_wait:
    mov eax, 76                      // NOTIFY_WAIT
    int 0x80
    ret
cathedral_notify_control:
    mov eax, 78                      // NOTIFY_CONTROL
    xor edx, edx
    int 0x80
    ret
cathedral_notify_send:
    stage_packet
    mov eax, 79                      // NOTIFY_SEND
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 0
cathedral_notify_receive:
    stage_packet
    mov eax, 80                      // NOTIFY_RECEIVE
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 1

cathedral_endpoint_receive:
    stage_packet
    mov eax, 37                      // IPC_RECEIVE_CAP
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 1

// Copy from one borrowed private array into fresh zeroed pages, then seal and
// unmap before returning its handle. No raw mapping escapes. Every failed phase
// releases the newly allocated object; caller data is never modified/retained.
cathedral_object_create:
    test rsi, rsi
    jz .Lobject_invalid
    cmp rsi, 16384
    ja .Lobject_invalid
    push r12
    push r13
    push r14
    mov r12, rdi                    // borrowed source
    mov r13, rsi                    // exact byte count
    lea rdi, [rsi + 4095]
    shr rdi, 12
    xor esi, esi
    xor edx, edx
    mov eax, 27                     // MEMORY_ALLOCATE
    int 0x80
    test rax, rax
    js .Lobject_done
    mov r14, rax                    // exclusively owned private handle
    mov rdi, r14
    mov eax, 28                     // MEMORY_ADDRESS
    int 0x80
    test rax, rax
    js .Lobject_release
    mov rdi, rax
    mov rsi, r12
    mov rcx, r13
    rep movsb
    mov rdi, r14
    xor esi, esi
    xor edx, edx
    mov eax, 59                     // MEMORY_FREEZE
    int 0x80
    test rax, rax
    jnz .Lobject_release
    mov eax, 61                     // MEMORY_UNMAP_OBJECT
    int 0x80
    test rax, rax
    jnz .Lobject_release
    mov rax, r14
    jmp .Lobject_done
.Lobject_release:
    mov r12, rax
    mov rdi, r14
    xor esi, esi
    xor edx, edx
    mov eax, 29                     // MEMORY_RELEASE
    int 0x80
    mov rax, r12
.Lobject_done:
    pop r14
    pop r13
    pop r12
    ret
.Lobject_invalid:
    mov rax, -22
    ret
cathedral_object_send:
    stage_packet
    mov eax, 56                     // IPC_SEND_MEMORY
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 0

cathedral_object_receive:
    stage_packet
    mov eax, 57                      // IPC_RECEIVE_MEMORY
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 1

// Copy one bounded chunk into a live private allocation. Authenticate mode and
// span via the kernel on cache miss and serve subsequent chunks from the
// per-task cache, invalidated on every local share/release/freeze/seal/unmap.
cathedral_private_write:
    test rcx, rcx
    jz .Lprivate_invalid
    cmp rcx, 8192
    ja .Lprivate_invalid
    mov r8, rdi                      // private handle
    mov r9, rsi                      // byte offset
    mov r10, rdx                     // borrowed source
    mov r11, rcx                     // exact byte count
    test r8, r8
    jz .Lprivate_slow
    mov rsi, r8
    and rsi, CATHEDRAL_MAP_CACHE_MASK
    shl rsi, 5
    mov rdx, CATHEDRAL_MAP_CACHE_BASE
    add rsi, rdx
    cmp qword ptr [rsi], r8
    jne .Lprivate_slow
    cmp qword ptr [rsi + 8], 4
    jne .Lprivate_slow
    mov rcx, r9
    add rcx, r11
    jc .Lprivate_invalid
    cmp rcx, qword ptr [rsi + 24]
    ja .Lprivate_invalid
    mov rax, qword ptr [rsi + 16]
    jmp .Lprivate_copy
.Lprivate_slow:
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 32                      // MEMORY_PAGES
    int 0x80
    test rax, rax
    js .Lprivate_done
    cmp rax, 512
    ja .Lprivate_invalid
    shl rax, 12
    mov rcx, r9
    add rcx, r11
    jc .Lprivate_invalid
    cmp rcx, rax
    ja .Lprivate_invalid
    push rax                         // preserve total_bytes across int 0x80
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 88                      // MEMORY_PRIVATE_ADDRESS
    int 0x80
    pop rdx
    test rax, rax
    js .Lprivate_done
    map_cache_store_r8 4
.Lprivate_copy:
    lea rdi, [rax + r9]
    mov rsi, r10
    mov rcx, r11
    rep movsb
    xor eax, eax
    ret
.Lprivate_invalid:
    mov rax, -22
.Lprivate_done:
    ret

// Freeze first, then remove the caller's alias. Failure leaves custody with the
// caller, which must release even if the first phase already sealed the object.
cathedral_object_freeze:
    map_cache_invalidate_rdi
    xor esi, esi
    xor edx, edx
    mov eax, 59                      // MEMORY_FREEZE
    int 0x80
    test rax, rax
    jnz .Lfreeze_done
    mov eax, 61                      // MEMORY_UNMAP_OBJECT
    int 0x80
.Lfreeze_done:
    ret

// The kernel already supports 48 interests. Stage all 768 borrowed bytes in
// one page-contained 1024-byte slot, preserving the caller's stack and inputs.
.section .text.cathedral_kernel_gate,"ax",@progbits
cathedral_wait_many:
    push rbp
    mov rbp, rsp
    sub rsp, 2048
    and rsp, -1024
    mov r8, rsi
    mov r9, rdx
    mov rsi, rdi
    mov rdi, rsp
    mov ecx, 96
    rep movsq
    mov eax, 68                      // EVENT_WAIT
    mov rdi, rsp
    mov rsi, r8
    mov rdx, r9
    int 0x80
    mov rsp, rbp
    pop rbp
    ret


// Child tasks. Launch, port and child names are kernel tickets scoped to this
// task; the kernel checks ownership of each one. Nothing here infers a PID.
cathedral_launch_at:
    mov eax, 7                       // TASK_LAUNCH
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_launch_port:
    mov eax, 49                      // TASK_LAUNCH_PORT
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_task_connect:
    mov eax, 11                      // TASK_CONNECT
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_task_cancel:
    mov eax, 13                      // TASK_CANCEL
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

// Stage the borrowed 176-byte spawn record in one 256-byte-aligned slot so the
// kernel's single-page copy-in never straddles a boundary. Nothing is written back.
cathedral_spawn_tree:
    mov eax, 40                      // TASK_SPAWN_TREE
    jmp cathedral_spawn_record
cathedral_spawn_begin:
    mov eax, 89                      // TASK_SPAWN_BEGIN
cathedral_spawn_record:
    push rbp
    mov rbp, rsp
    sub rsp, 512
    and rsp, -256
    mov r8, rdi
    mov rdi, rsp
    mov ecx, 22
    rep movsq
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    mov rsp, rbp
    pop rbp
    ret

// Complete result is [status, child]; pending/error leaves the receipt retained.
cathedral_spawn_result:
    mov r8, rdi
    mov r9, rdx
    mov rdi, rsi
    stage_buffer
    mov eax, 90                      // TASK_SPAWN_RESULT
    mov rdi, r8
    mov rsi, rsp
    mov rdx, r9
    int 0x80
    finish_buffer 1

// The kernel writes the 40-byte exit record; copy it back into the borrowed array.
cathedral_task_wait:
    mov r8, rdi
    mov rdi, rsi
    stage_buffer
    mov eax, 9                       // TASK_WAIT
    mov rdi, r8
    mov rsi, rsp
    mov edx, 40
    int 0x80
    finish_buffer 1

cathedral_endpoint_send:
    stage_packet
    mov eax, 36                      // IPC_SEND_CAP
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 0

// Own-account budget snapshots: 48 and 32 writable bytes within the 64-byte stage.
cathedral_resource_budget:
    stage_buffer
    mov eax, 43                      // RESOURCE_BUDGET
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    int 0x80
    finish_buffer 1
cathedral_notification_budget:
    stage_buffer
    mov eax, 81                      // NOTIFY_BUDGET
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    int 0x80
    finish_buffer 1

// Executables and funded reservations. Launch, image and executable names are
// kernel tickets scoped to this task; records are staged in one aligned slot.
cathedral_image_at:
    mov eax, 50                      // TASK_IMAGE_AT
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_image_from_object:
    mov eax, 69                      // TASK_IMAGE_FROM_OBJECT
    xor edx, edx
    int 0x80
    ret
cathedral_image_release:
    mov eax, 72                      // TASK_IMAGE_RELEASE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_task_reserve:
    push rbp
    mov rbp, rsp
    sub rsp, 128
    and rsp, -64
    mov r8, rdi
    mov rdi, rsp
    mov ecx, 6
    rep movsq
    mov eax, 46                      // TASK_RESERVE
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    mov rsp, rbp
    pop rbp
    ret
cathedral_task_release:
    mov eax, 47                      // TASK_RELEASE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_pool_assign:
    mov eax, 48                      // TASK_POOL_ASSIGN
    xor edx, edx
    int 0x80
    ret
cathedral_image_allow:
    mov eax, 52                      // TASK_IMAGE_ALLOW
    xor edx, edx
    int 0x80
    ret
cathedral_cpu_assign:
    mov eax, 53                      // TASK_CPU_ASSIGN
    xor edx, edx
    int 0x80
    ret
cathedral_physical_assign:
    mov eax, 55                      // PHYSICAL_ASSIGN
    xor edx, edx
    int 0x80
    ret
cathedral_resource_assign:
    push rbp
    mov rbp, rsp
    sub rsp, 128
    and rsp, -64
    mov r8, rdi
    mov rdi, rsp
    mov ecx, 3
    rep movsq
    mov eax, 44                      // RESOURCE_ASSIGN
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    mov rsp, rbp
    pop rbp
    ret

cathedral_link_handle:
    mov eax, 21                      // LINK_HANDLE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_link_connect:
    mov eax, 22                      // LINK_CONNECT
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

// Funding a live launch. The five increments are staged in one aligned slot.
cathedral_resource_grow:
    push rbp
    mov rbp, rsp
    sub rsp, 128
    and rsp, -64
    mov r8, rdi
    mov rdi, rsp
    mov ecx, 5
    rep movsq
    mov eax, 71                      // RESOURCE_GROW
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    mov rsp, rbp
    pop rbp
    ret
cathedral_physical_budget:
    stage_buffer
    mov eax, 54                      // PHYSICAL_BUDGET
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    int 0x80
    finish_buffer 1
cathedral_pool_available:
    mov eax, 51                      // TASK_POOL_AVAILABLE
    xor edi, edi
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

.section .note.GNU-stack,"",@progbits

.section .text.cathedral_kernel_gate,"ax",@progbits
cathedral_task_cancel_begin:
    mov eax, 91                      // TASK_CANCEL_BEGIN
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_task_try_wait:
    mov r8, rdi
    mov rdi, rsi
    stage_buffer
    mov eax, 92                      // TASK_TRY_WAIT
    mov rdi, r8
    mov rsi, rsp
    mov edx, 40
    int 0x80
    finish_buffer 1

cathedral_keyboard_read:
    mov eax, 17                      // KEYBOARD_READ
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_keyboard_write:
    mov eax, 18                      // KEYBOARD_WRITE
    xor edx, edx
    int 0x80
    ret
cathedral_keyboard_read_until:
    mov eax, 20                      // KEYBOARD_READ_UNTIL
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_input_virtual_pointer:
    push rbp
    mov rbp, rsp
    push r12
    sub rsp, 128
    and rsp, -64
    mov r12, rdx                     // caller reply [u32; 4]
    mov qword ptr [rsp], 0
    mov qword ptr [rsp + 8], 0
    mov eax, 70                      // INPUT_VIRTUAL_POINTER
    mov rdx, rsp
    int 0x80
    mov r8, qword ptr [rsp]
    mov r9, qword ptr [rsp + 8]
    mov qword ptr [r12], r8
    mov qword ptr [r12 + 8], r9
    mov r12, qword ptr [rbp - 8]
    mov rsp, rbp
    pop rbp
    ret

cathedral_display_info:
    push rbp
    mov rbp, rsp
    push r12
    sub rsp, 128
    and rsp, -64
    mov r12, rdi
    mov eax, 16                      // DISPLAY_INFO
    mov rdi, rsp
    mov esi, 48
    xor edx, edx
    int 0x80
    mov rsi, rsp
    mov rdi, r12
    mov ecx, 6
    rep movsq
    mov r12, qword ptr [rbp - 8]
    mov rsp, rbp
    pop rbp
    ret
cathedral_display_write_row:
    push rbp
    mov rbp, rsp
    sub rsp, 128
    and rsp, -64
    mov r8, rdi                      // byte_offset
    mov r9, rsi                      // pixels_ptr
    mov r10, rdx                     // count
    test r10, r10
    jz .Ldisp_ok
    cmp r10, 512
    ja .Ldisp_invalid
    test r8, 3
    jnz .Ldisp_invalid
    mov eax, 16                      // DISPLAY_INFO
    mov rdi, rsp
    mov esi, 48
    xor edx, edx
    int 0x80
    test rax, rax
    js .Ldisp_done
    mov r11, qword ptr [rsp]         // framebuffer base
    mov rax, qword ptr [rsp + 8]     // framebuffer bytes
    mov rcx, r10
    shl rcx, 2                       // byte_count = count * 4
    add rcx, r8
    jc .Ldisp_invalid
    cmp rcx, rax
    ja .Ldisp_invalid
    lea rdi, [r11 + r8]
    mov rsi, r9
    mov rcx, r10
    rep movsd
.Ldisp_ok:
    xor eax, eax
    jmp .Ldisp_done
.Ldisp_invalid:
    mov rax, -22                     // INVALID_ARGUMENT
.Ldisp_done:
    mov rsp, rbp
    pop rbp
    ret
cathedral_display_read_pixel:
    push rbp
    mov rbp, rsp
    sub rsp, 128
    and rsp, -64
    mov r8, rdi                      // byte_offset
    test r8, 3
    jnz .Ldisp_read_invalid
    mov eax, 16                      // DISPLAY_INFO
    mov rdi, rsp
    mov esi, 48
    xor edx, edx
    int 0x80
    test rax, rax
    js .Ldisp_read_done
    mov r11, qword ptr [rsp]         // framebuffer base
    mov rcx, qword ptr [rsp + 8]     // framebuffer bytes
    mov rdx, r8
    add rdx, 4
    jc .Ldisp_read_invalid
    cmp rdx, rcx
    ja .Ldisp_read_invalid
    mov eax, dword ptr [r11 + r8]    // zero-extended 32-bit pixel
    jmp .Ldisp_read_done
.Ldisp_read_invalid:
    mov rax, -22                     // INVALID_ARGUMENT
.Ldisp_read_done:
    mov rsp, rbp
    pop rbp
    ret

cathedral_disk_register_read:
    mov eax, 24                      // DISK_REGISTER_READ
    xor esi, esi
    xor edx, edx
    int 0x80
    ret
cathedral_disk_register_write:
    mov eax, 25                      // DISK_REGISTER_WRITE
    xor edx, edx
    int 0x80
    ret
cathedral_disk_transfer:
    push rbp
    mov rbp, rsp
    push r12
    sub rsp, 1024
    and rsp, -512
    mov r12, rdi                     // caller [u8; 512]
    mov r8, rsi                      // write flag
    test r8, r8
    jz .Ldisk_call
    mov rsi, r12
    mov rdi, rsp
    mov ecx, 64
    rep movsq
.Ldisk_call:
    mov eax, 26                      // DISK_TRANSFER
    mov rdi, rsp
    mov rsi, r8
    mov edx, 512
    int 0x80
    test rax, rax
    js .Ldisk_done
    test r8, r8
    jnz .Ldisk_done
    mov rsi, rsp
    mov rdi, r12
    mov ecx, 64
    rep movsq
.Ldisk_done:
    mov r12, qword ptr [rbp - 8]
    mov rsp, rbp
    pop rbp
    ret

cathedral_write_bytes:
    push rbp
    mov rbp, rsp
    sub rsp, 512
    and rsp, -256
    mov r9, rsi
    mov rsi, rdi
    mov rdi, rsp
    mov ecx, 32
    rep movsq
    xor eax, eax                     // WRITE
    mov rdi, rsp
    mov rsi, r9
    xor edx, edx
    int 0x80
    mov rsp, rbp
    pop rbp
    ret

cathedral_memory_pages:
    mov eax, 32                      // MEMORY_PAGES
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

cathedral_memory_map_object:
    mov eax, 60                      // MEMORY_MAP_OBJECT
    xor esi, esi
    xor edx, edx
    int 0x80
    test rax, rax
    js .Lmap_obj_done
    xor eax, eax
.Lmap_obj_done:
    ret

cathedral_object_read_pixels:
    mov r8, rdi                      // sealed object handle
    mov r9, rsi                      // byte_offset
    mov r10, rdx                     // destination [u32; 512]
    mov r11, rcx                     // pixel count
    test r11, r11
    jz .Lobj_px_ok
    cmp r11, 512
    ja .Lobj_px_invalid
    test r9, 3
    jnz .Lobj_px_invalid
    test r8, r8
    jz .Lobj_px_slow
    mov rsi, r8
    and rsi, CATHEDRAL_MAP_CACHE_MASK
    shl rsi, 5
    mov rdx, CATHEDRAL_MAP_CACHE_BASE
    add rsi, rdx
    cmp qword ptr [rsi], r8
    jne .Lobj_px_slow
    cmp qword ptr [rsi + 8], 3
    jne .Lobj_px_slow
    mov rcx, r11
    shl rcx, 2                       // copy_bytes = count * 4
    add rcx, r9
    jc .Lobj_px_invalid
    cmp rcx, qword ptr [rsi + 24]
    ja .Lobj_px_invalid
    mov rax, qword ptr [rsi + 16]
    jmp .Lobj_px_copy
.Lobj_px_slow:
    mov rdi, r8
    mov eax, 32                      // MEMORY_PAGES
    xor esi, esi
    xor edx, edx
    int 0x80
    test rax, rax
    js .Lobj_px_done
    cmp rax, 512
    ja .Lobj_px_invalid
    shl rax, 12                      // total bytes = pages * 4096
    mov rcx, r11
    shl rcx, 2                       // copy_bytes = count * 4
    add rcx, r9
    jc .Lobj_px_invalid
    cmp rcx, rax
    ja .Lobj_px_invalid
    push rax                         // preserve total_bytes across int 0x80
    mov eax, 60                      // MEMORY_MAP_OBJECT
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    int 0x80
    pop rdx
    test rax, rax
    js .Lobj_px_done
    map_cache_store_r8 3
.Lobj_px_copy:
    lea rsi, [rax + r9]
    mov rdi, r10
    mov rcx, r11
    rep movsd
.Lobj_px_ok:
    xor eax, eax
.Lobj_px_done:
    ret
.Lobj_px_invalid:
    mov rax, -22                     // INVALID_ARGUMENT
    ret

cathedral_legacy_shared_accept:
    mov eax, 31                      // MEMORY_MAP
    xor edx, edx
    int 0x80
    ret

cathedral_legacy_shared_read_bytes:
    mov r8, rdi                      // accepted legacy shared handle
    mov r9, rsi                      // byte_offset
    mov r10, rdx                     // destination [u8; 2048]
    mov r11, rcx                     // byte count
    test r11, r11
    jz .Lleg_rd_ok
    cmp r11, 2048
    ja .Lleg_rd_invalid
    mov eax, 32                      // MEMORY_PAGES
    xor esi, esi
    xor edx, edx
    int 0x80
    test rax, rax
    js .Lleg_rd_done
    cmp rax, 512
    ja .Lleg_rd_invalid
    shl rax, 12                      // total bytes = pages * 4096
    mov rcx, r9
    add rcx, r11
    jc .Lleg_rd_invalid
    cmp rcx, rax
    ja .Lleg_rd_invalid
    mov eax, 28                      // MEMORY_ADDRESS
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    int 0x80
    test rax, rax
    js .Lleg_rd_done
    lea rsi, [rax + r9]
    mov rdi, r10
    mov rcx, r11
    rep movsb
.Lleg_rd_ok:
    xor eax, eax
.Lleg_rd_done:
    ret
.Lleg_rd_invalid:
    mov rax, -22                     // INVALID_ARGUMENT
    ret

// Copy one bounded byte range from a sealed read-only memory object into a
// private caller array. Authenticates via the kernel on cache miss and serves
// subsequent reads from the per-task mapping cache.
cathedral_object_read_bytes:
    test rcx, rcx
    jz .Lobj_read_invalid
    cmp rcx, 4096
    ja .Lobj_read_invalid
    mov r8, rdi                      // sealed object handle
    mov r9, rsi                      // byte offset
    mov r10, rdx                     // borrowed destination [u8; 4096]
    mov r11, rcx                     // exact byte count
    test r8, r8
    jz .Lobj_read_slow
    mov rsi, r8
    and rsi, CATHEDRAL_MAP_CACHE_MASK
    shl rsi, 5
    mov rdx, CATHEDRAL_MAP_CACHE_BASE
    add rsi, rdx
    cmp qword ptr [rsi], r8
    jne .Lobj_read_slow
    cmp qword ptr [rsi + 8], 3
    jne .Lobj_read_slow
    mov rcx, r9
    add rcx, r11
    jc .Lobj_read_invalid
    cmp rcx, qword ptr [rsi + 24]
    ja .Lobj_read_invalid
    mov rax, qword ptr [rsi + 16]
    jmp .Lobj_read_copy
.Lobj_read_slow:
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 32                      // MEMORY_PAGES
    int 0x80
    test rax, rax
    js .Lobj_read_done
    cmp rax, 512
    ja .Lobj_read_invalid
    shl rax, 12
    mov rcx, r9
    add rcx, r11
    jc .Lobj_read_invalid
    cmp rcx, rax
    ja .Lobj_read_invalid
    push rax                         // preserve total_bytes across int 0x80
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 60                      // MEMORY_MAP_OBJECT
    int 0x80
    pop rdx
    test rax, rax
    js .Lobj_read_done
    map_cache_store_r8 3
.Lobj_read_copy:
    lea rsi, [rax + r9]
    mov rdi, r10
    mov rcx, r11
    rep movsb
    xor eax, eax
    ret
.Lobj_read_invalid:
    mov rax, -22
.Lobj_read_done:
    ret

// Copy one bounded byte range into a live private allocation.
cathedral_private_write_bytes:
    test rcx, rcx
    jz .Lpriv_wb_invalid
    cmp rcx, 4096
    ja .Lpriv_wb_invalid
    mov r8, rdi                      // private handle
    mov r9, rsi                      // byte offset
    mov r10, rdx                     // borrowed source [u8; 4096]
    mov r11, rcx                     // exact byte count
    test r8, r8
    jz .Lpriv_wb_slow
    mov rsi, r8
    and rsi, CATHEDRAL_MAP_CACHE_MASK
    shl rsi, 5
    mov rdx, CATHEDRAL_MAP_CACHE_BASE
    add rsi, rdx
    cmp qword ptr [rsi], r8
    jne .Lpriv_wb_slow
    cmp qword ptr [rsi + 8], 4
    jne .Lpriv_wb_slow
    mov rcx, r9
    add rcx, r11
    jc .Lpriv_wb_invalid
    cmp rcx, qword ptr [rsi + 24]
    ja .Lpriv_wb_invalid
    mov rax, qword ptr [rsi + 16]
    jmp .Lpriv_wb_copy
.Lpriv_wb_slow:
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 32                      // MEMORY_PAGES
    int 0x80
    test rax, rax
    js .Lpriv_wb_done
    cmp rax, 512
    ja .Lpriv_wb_invalid
    shl rax, 12
    mov rcx, r9
    add rcx, r11
    jc .Lpriv_wb_invalid
    cmp rcx, rax
    ja .Lpriv_wb_invalid
    push rax                         // preserve total_bytes across int 0x80
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 88                      // MEMORY_PRIVATE_ADDRESS
    int 0x80
    pop rdx
    test rax, rax
    js .Lpriv_wb_done
    map_cache_store_r8 4
.Lpriv_wb_copy:
    lea rdi, [rax + r9]
    mov rsi, r10
    mov rcx, r11
    rep movsb
    xor eax, eax
    ret
.Lpriv_wb_invalid:
    mov rax, -22
.Lpriv_wb_done:
    ret

cathedral_ipc_budget:
    stage_buffer
    mov eax, 41                      // IPC_BUDGET
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    int 0x80
    finish_buffer 1

cathedral_task_executable:
    mov eax, 45                      // TASK_EXECUTABLE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

cathedral_legacy_shared_seal:
    map_cache_invalidate_rdi
    mov eax, 30                      // MEMORY_SEAL
    xor edx, edx
    int 0x80
    ret

// Stage up to 48 receive handles for IPC_WAIT_MANY. Passing count == -1 probes
// kernel copy-in bounds with BAD_ADDRESS (-1, 1) without accepting arbitrary
// caller pointers; counts > 48 pass a null address so the kernel rejects count.
cathedral_ipc_wait_many:
    cmp rsi, -1
    jne .Lipc_wm_check
    mov rdi, -1
    mov esi, 1
    jmp .Lipc_wm_raw
.Lipc_wm_check:
    cmp rsi, 48
    ja .Lipc_wm_over
    push rbp
    mov rbp, rsp
    sub rsp, 1024
    and rsp, -512
    mov r8, rsi
    mov r9, rdx
    mov rsi, rdi
    mov rdi, rsp
    mov ecx, 48
    rep movsq
    mov eax, 33                      // IPC_WAIT_MANY
    mov rdi, rsp
    mov rsi, r8
    mov rdx, r9
    int 0x80
    mov rsp, rbp
    pop rbp
    ret
.Lipc_wm_over:
    xor edi, edi
.Lipc_wm_raw:
    mov eax, 33                      // IPC_WAIT_MANY
    int 0x80
    ret

// Probe kernel PHYSICAL_BUDGET and TASK_RESERVE validation against fixed
// invalid addresses (0, -1, 0x8000207ff8) and non-zero reserved arguments
// without accepting arbitrary caller pointers.
cathedral_physical_budget_probe:
    cmp rdi, 2
    ja .Lphys_probe_invalid
    test rdi, rdi
    jz .Lphys_probe_call
    cmp rdi, 1
    jne .Lphys_probe_straddle
    mov rdi, -1
    jmp .Lphys_probe_call
.Lphys_probe_straddle:
    movabs rdi, 0x8000207ff8
.Lphys_probe_call:
    mov eax, 54                      // PHYSICAL_BUDGET
    int 0x80
    ret
.Lphys_probe_invalid:
    mov rax, -22
    ret

cathedral_task_reserve_probe:
    cmp rsi, 2
    ja .Lres_probe_invalid
    test rsi, rsi
    jz .Lres_probe_call
    cmp rsi, 1
    jne .Lres_probe_straddle
    mov rsi, -1
    jmp .Lres_probe_call
.Lres_probe_straddle:
    movabs rsi, 0x8000207ff8
.Lres_probe_call:
    mov eax, 46                      // TASK_RESERVE
    int 0x80
    ret
.Lres_probe_invalid:
    mov rax, -22
    ret

cathedral_task_spawn:
    mov eax, 8                       // TASK_SPAWN
    xor edx, edx
    int 0x80
    ret

cathedral_task_port:
    mov eax, 10                      // TASK_PORT
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

// The kernel writes the 40-byte exit record; copy all 5 words back to caller.
cathedral_task_wait_until:
    push rbp
    mov rbp, rsp
    push r12
    sub rsp, 128
    and rsp, -64
    mov r8, rdi                      // child
    mov r12, rsi                     // caller outcome [u64; 5]
    mov r9, rdx                      // deadline
    mov qword ptr [rsp], 0
    mov qword ptr [rsp + 8], 0
    mov qword ptr [rsp + 16], 0
    mov qword ptr [rsp + 24], 0
    mov qword ptr [rsp + 32], 0
    mov eax, 14                      // TASK_WAIT_UNTIL
    mov rdi, r8
    mov rsi, rsp
    mov rdx, r9
    int 0x80
    mov rsi, rsp
    mov rdi, r12
    mov ecx, 5
    rep movsq
    mov r12, qword ptr [rbp - 8]
    mov rsp, rbp
    pop rbp
    ret

// Fixed hostile display/framebuffer probes for display-lab without accepting
// arbitrary caller pointers:
//   0: DISPLAY_INFO/WRITE bad-address and short-buffer checks (returns 0 on pass)
//   1: deliberate NX probe jumping to framebuffer::USER_ADDRESS (0x8010000000)
//   2: deliberate lower guard-page read at USER_ADDRESS - 4096, then ud2
//   3: deliberate upper guard-page read at USER_ADDRESS + arg, then ud2
//   4: deliberate unmapped framebuffer read at USER_ADDRESS, then ud2
//   5: deliberate invalid-opcode fault (ud2)
cathedral_display_probe:
    cmp rdi, 5
    ja .Ldisp_probe_invalid
    test rdi, rdi
    jz .Ldisp_probe_syscalls
    cmp rdi, 1
    je .Ldisp_probe_nx
    cmp rdi, 2
    je .Ldisp_probe_low_guard
    cmp rdi, 3
    je .Ldisp_probe_high_guard
    cmp rdi, 4
    je .Ldisp_probe_unmapped
    ud2
.Ldisp_probe_syscalls:
    xor edi, edi
    mov esi, 48
    xor edx, edx
    mov eax, 16                      // DISPLAY_INFO
    int 0x80
    cmp rax, -14
    jne .Ldisp_probe_fail1
    mov rdi, -1
    mov esi, 48
    xor edx, edx
    mov eax, 16                      // DISPLAY_INFO
    int 0x80
    cmp rax, -14
    jne .Ldisp_probe_fail2
    lea rdi, [rip + cathedral_kernel_gate]
    mov esi, 48
    xor edx, edx
    mov eax, 16                      // DISPLAY_INFO
    int 0x80
    cmp rax, -14
    jne .Ldisp_probe_fail3
    movabs rdi, 0x0000008010000000
    mov esi, 48
    xor edx, edx
    mov eax, 16                      // DISPLAY_INFO
    int 0x80
    cmp rax, -14
    jne .Ldisp_probe_fail4
    xor edi, edi
    mov esi, 47
    xor edx, edx
    mov eax, 16                      // DISPLAY_INFO
    int 0x80
    cmp rax, -22
    jne .Ldisp_probe_fail5
    movabs rdi, 0x0000008010000000
    mov esi, 4
    xor edx, edx
    xor eax, eax                     // WRITE
    int 0x80
    cmp rax, -14
    jne .Ldisp_probe_fail6
    xor eax, eax
    ret
.Ldisp_probe_fail1:
    mov eax, 1
    ret
.Ldisp_probe_fail2:
    mov eax, 2
    ret
.Ldisp_probe_fail3:
    mov eax, 3
    ret
.Ldisp_probe_fail4:
    mov eax, 4
    ret
.Ldisp_probe_fail5:
    mov eax, 5
    ret
.Ldisp_probe_fail6:
    mov eax, 6
    ret
.Ldisp_probe_nx:
    movabs rax, 0x0000008010000000
    jmp rax
.Ldisp_probe_low_guard:
    movabs rax, 0x000000800ffff000
    mov rax, qword ptr [rax]
    ud2
.Ldisp_probe_high_guard:
    movabs rax, 0x0000008010000000
    add rax, rsi
    mov rax, qword ptr [rax]
    ud2
.Ldisp_probe_unmapped:
    movabs rax, 0x0000008010000000
    mov rax, qword ptr [rax]
    ud2
.Ldisp_probe_invalid:
    mov rax, -22
    ret

// Dispatch the non-DMA device register/IRQ syscalls by op index (0..=7),
// forwarding handle/index, arg1, and arg2 directly so invalid offsets, byte
// values, and stale handles exercise kernel validation unchanged.
cathedral_device_op:
    cmp rdi, 7
    ja .Ldev_op_invalid
    mov r8, rdi
    mov rdi, rsi
    mov rsi, rdx
    mov rdx, rcx
    test r8, r8
    jz .Ldev_handle
    cmp r8, 1
    je .Ldev_read8
    cmp r8, 2
    je .Ldev_write8
    cmp r8, 3
    je .Ldev_irq_wait
    cmp r8, 4
    je .Ldev_irq_arm
    cmp r8, 5
    je .Ldev_release
    cmp r8, 6
    je .Ldev_read32
    mov eax, 98                      // DEVICE_WRITE32
    jmp .Ldev_call
.Ldev_read32:
    mov eax, 97                      // DEVICE_READ32
    jmp .Ldev_call
.Ldev_release:
    mov eax, 67                      // DEVICE_RELEASE
.Ldev_call:
    int 0x80
    ret
.Ldev_handle:
    mov eax, 62                      // DEVICE_HANDLE
    int 0x80
    ret
.Ldev_read8:
    mov eax, 63                      // DEVICE_READ8
    int 0x80
    ret
.Ldev_write8:
    mov eax, 64                      // DEVICE_WRITE8
    int 0x80
    ret
.Ldev_irq_wait:
    mov eax, 65                      // DEVICE_IRQ_WAIT
    int 0x80
    ret
.Ldev_irq_arm:
    mov eax, 66                      // DEVICE_IRQ_ARM
    int 0x80
    ret
.Ldev_op_invalid:
    mov rax, -22
    ret

// Probe kernel EVENT_WAIT validation against a null record pointer:
//   mode 0: EVENT_WAIT(0, 1, deadline) -> BAD_ADDRESS
//   mode 1: EVENT_WAIT(0, MAX_WAIT_HANDLES + 1, deadline) -> INVALID_ARGUMENT
cathedral_device_event_probe:
    cmp rdi, 1
    ja .Ldev_ev_invalid
    mov rdx, rsi
    test rdi, rdi
    jz .Ldev_ev_bad_addr
    xor edi, edi
    mov esi, 49
    jmp .Ldev_ev_call
.Ldev_ev_bad_addr:
    xor edi, edi
    mov esi, 1
.Ldev_ev_call:
    mov eax, 68                      // EVENT_WAIT
    int 0x80
    ret
.Ldev_ev_invalid:
    mov rax, -22
    ret

cathedral_ipc_revoke:
    mov eax, 6                       // IPC_REVOKE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

cathedral_ipc_receive_until:
    mov r8, rdi                      // handle
    mov r9, rdx                      // deadline
    mov rdi, rsi                     // caller buffer [u64; 8]
    stage_buffer
    mov eax, 19                      // IPC_RECEIVE_UNTIL
    mov rdi, r8
    mov rsi, rsp
    mov rdx, r9
    int 0x80
    finish_buffer 1

// Fixed hostile raw IPC ABI probes without accepting arbitrary caller pointers:
//   op 0 (IPC_SEND): mode 0 = (-1, 8), mode 1 = (0, 65)
//   op 1 (IPC_RECEIVE): modes 0..=6 = (0,8), (-1,8), (0x800000000000,8),
//     (0x8000208000,8), (rodata,8), (0x8000207ffc,8), (0,65)
//   op 2 (IPC_RECEIVE_UNTIL, deadline 0): modes 0..=3 = 0, -1, rodata, 0x8000207fe0
//   op 3 (IPC_RECEIVE short 2-byte stack buffer -> TOO_SMALL)
cathedral_ipc_probe:
    cmp rdi, 3
    ja .Lipc_probe_invalid
    mov r8, rsi                      // handle
    mov r9, rdx                      // mode
    test rdi, rdi
    jz .Lipc_probe_send
    cmp rdi, 1
    je .Lipc_probe_recv
    cmp rdi, 2
    je .Lipc_probe_until
    // op == 3: short 2-byte receive
    push rbp
    mov rbp, rsp
    sub rsp, 128
    and rsp, -64
    mov rdi, r8
    mov rsi, rsp
    mov edx, 2
    mov eax, 5                       // IPC_RECEIVE
    int 0x80
    mov rsp, rbp
    pop rbp
    ret
.Lipc_probe_send:
    cmp r9, 1
    ja .Lipc_probe_invalid
    mov rdi, r8
    test r9, r9
    jz .Lipc_probe_send_bad_addr
    xor esi, esi
    mov edx, 65
    jmp .Lipc_probe_send_call
.Lipc_probe_send_bad_addr:
    mov rsi, -1
    mov edx, 8
.Lipc_probe_send_call:
    mov eax, 4                       // IPC_SEND
    int 0x80
    ret
.Lipc_probe_recv:
    cmp r9, 6
    ja .Lipc_probe_invalid
    mov rdi, r8
    mov edx, 8
    test r9, r9
    jz .Lipc_probe_recv_null
    cmp r9, 1
    je .Lipc_probe_recv_max
    cmp r9, 2
    je .Lipc_probe_recv_noncanon
    cmp r9, 3
    je .Lipc_probe_recv_guard
    cmp r9, 4
    je .Lipc_probe_recv_rodata
    cmp r9, 5
    je .Lipc_probe_recv_straddle
    xor esi, esi
    mov edx, 65
    jmp .Lipc_probe_recv_call
.Lipc_probe_recv_null:
    xor esi, esi
    jmp .Lipc_probe_recv_call
.Lipc_probe_recv_max:
    mov rsi, -1
    jmp .Lipc_probe_recv_call
.Lipc_probe_recv_noncanon:
    movabs rsi, 0x0000800000000000
    jmp .Lipc_probe_recv_call
.Lipc_probe_recv_guard:
    movabs rsi, 0x0000008000208000
    jmp .Lipc_probe_recv_call
.Lipc_probe_recv_rodata:
    lea rsi, [rip + cathedral_kernel_gate]
    jmp .Lipc_probe_recv_call
.Lipc_probe_recv_straddle:
    movabs rsi, 0x0000008000207ffc
.Lipc_probe_recv_call:
    mov eax, 5                       // IPC_RECEIVE
    int 0x80
    ret
.Lipc_probe_until:
    cmp r9, 3
    ja .Lipc_probe_invalid
    mov rdi, r8
    xor edx, edx
    test r9, r9
    jz .Lipc_probe_until_null
    cmp r9, 1
    je .Lipc_probe_until_max
    cmp r9, 2
    je .Lipc_probe_until_rodata
    movabs rsi, 0x0000008000207fe0
    jmp .Lipc_probe_until_call
.Lipc_probe_until_null:
    xor esi, esi
    jmp .Lipc_probe_until_call
.Lipc_probe_until_max:
    mov rsi, -1
    jmp .Lipc_probe_until_call
.Lipc_probe_until_rodata:
    lea rsi, [rip + cathedral_kernel_gate]
.Lipc_probe_until_call:
    mov eax, 19                      // IPC_RECEIVE_UNTIL
    int 0x80
    ret
.Lipc_probe_invalid:
    mov rax, -22
    ret

cathedral_memory_allocate_raw:
    mov eax, 27                      // MEMORY_ALLOCATE
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

cathedral_memory_address:
    mov eax, 28                      // MEMORY_ADDRESS
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

// Fill an owned writable mapping with byte_val (all pages, or 64 bytes if head_only != 0)
// without exposing raw mapped addresses to Omega.
cathedral_memory_raw_fill:
    mov r8, rdi                      // handle
    mov r9, rsi                      // byte_val
    mov r10, rdx                     // head_only
    xor esi, esi
    xor edx, edx
    mov eax, 28                      // MEMORY_ADDRESS
    int 0x80
    test rax, rax
    js .Lraw_fill_done
    mov r11, rax                     // base address
    test r10, r10
    jnz .Lraw_fill_head
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 32                      // MEMORY_PAGES
    int 0x80
    test rax, rax
    js .Lraw_fill_done
    cmp rax, 512
    ja .Lraw_fill_invalid
    shl rax, 12                      // pages * 4096
    mov rcx, rax
    jmp .Lraw_fill_write
.Lraw_fill_head:
    mov ecx, 64
.Lraw_fill_write:
    mov rdi, r11
    mov rax, r9
    rep stosb
    xor eax, eax
    ret
.Lraw_fill_invalid:
    mov rax, -22
.Lraw_fill_done:
    ret

// Check every byte of a live mapping equals byte_val (all pages, or 64 bytes if head_only != 0).
// Returns 0 on match, IO_ERROR (-5) on mismatch, or the kernel error code.
cathedral_memory_raw_check:
    mov r8, rdi                      // handle
    mov r9, rsi                      // byte_val
    mov r10, rdx                     // head_only
    xor esi, esi
    xor edx, edx
    mov eax, 28                      // MEMORY_ADDRESS
    int 0x80
    test rax, rax
    js .Lraw_chk_done
    mov r11, rax                     // base address
    test r10, r10
    jnz .Lraw_chk_head
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 32                      // MEMORY_PAGES
    int 0x80
    test rax, rax
    js .Lraw_chk_done
    cmp rax, 512
    ja .Lraw_chk_invalid
    shl rax, 12                      // pages * 4096
    mov rcx, rax
    jmp .Lraw_chk_loop_init
.Lraw_chk_head:
    mov ecx, 64
.Lraw_chk_loop_init:
    xor edx, edx
.Lraw_chk_loop:
    cmp rdx, rcx
    je .Lraw_chk_ok
    movzx eax, byte ptr [r11 + rdx]
    cmp al, r9b
    jne .Lraw_chk_mismatch
    inc rdx
    jmp .Lraw_chk_loop
.Lraw_chk_ok:
    xor eax, eax
    ret
.Lraw_chk_mismatch:
    mov rax, -5
    ret
.Lraw_chk_invalid:
    mov rax, -22
.Lraw_chk_done:
    ret

// Deliberately forbidden ring-3 memory probe for disposable memory-lab workers:
//   mode 1: write byte at addr
//   mode 2: execute (call) addr
//   other:  read byte at addr
// Falls through to ud2 if the access unexpectedly succeeds.
cathedral_memory_fault_probe:
    cmp rsi, 1
    je .Lmem_fault_write
    cmp rsi, 2
    je .Lmem_fault_exec
    mov al, byte ptr [rdi]
    ud2
.Lmem_fault_write:
    mov byte ptr [rdi], 1
    ud2
.Lmem_fault_exec:
    call rdi
    ud2

// Raw IPC_RECEIVE(handle, addr, 64) for memory-lab copyout probes.
cathedral_memory_copyout_probe:
    mov edx, 64
    mov eax, 5                       // IPC_RECEIVE
    int 0x80
    ret

cathedral_cpu_read:
    mov r8, rdi
    mov rdi, rsi
    stage_buffer
    mov eax, 42                      // CPU_READ
    mov rdi, r8
    mov rsi, rsp
    mov edx, 8
    int 0x80
    finish_buffer 1

// Stage the borrowed 56-byte TASK_SPAWN_WITH record in one 64-byte-aligned slot.
cathedral_task_spawn_with:
    push rbp
    mov rbp, rsp
    sub rsp, 128
    and rsp, -64
    mov r8, rdi
    mov rdi, rsp
    mov ecx, 7
    rep movsq
    mov eax, 38                      // TASK_SPAWN_WITH
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    mov rsp, rbp
    pop rbp
    ret

// Fixed hostile supervision ABI probes without accepting arbitrary caller pointers:
//   mode 0 (TASK_WAIT on handle): (0,40), (-1,40), (rodata,40) -> BAD_ADDRESS;
//     (0,39) -> INVALID_ARGUMENT. Returns 0 on pass, 1..=4 on failure.
//   mode 1 (CLOCK_READ and CPU_READ on handle): (0,0,8) -> BAD_HANDLE;
//     (h,0,8), (h,-1,8), (h,rodata,8) -> BAD_ADDRESS; (h,0,7) -> INVALID_ARGUMENT.
//     Returns 0 on pass, 1..=10 on failure.
cathedral_supervision_probe:
    cmp rdi, 1
    ja .Lsup_probe_invalid
    mov r8, rsi                      // child or clock handle
    test rdi, rdi
    jnz .Lsup_probe_clock
    mov rdi, r8
    xor esi, esi
    mov edx, 40
    mov eax, 9                       // TASK_WAIT
    int 0x80
    cmp rax, -14
    jne .Lsup_probe_fail1
    mov rdi, r8
    mov rsi, -1
    mov edx, 40
    mov eax, 9                       // TASK_WAIT
    int 0x80
    cmp rax, -14
    jne .Lsup_probe_fail2
    mov rdi, r8
    lea rsi, [rip + cathedral_kernel_gate]
    mov edx, 40
    mov eax, 9                       // TASK_WAIT
    int 0x80
    cmp rax, -14
    jne .Lsup_probe_fail3
    mov rdi, r8
    xor esi, esi
    mov edx, 39
    mov eax, 9                       // TASK_WAIT
    int 0x80
    cmp rax, -22
    jne .Lsup_probe_fail4
    xor eax, eax
    ret
.Lsup_probe_clock:
    mov eax, 12                      // CLOCK_READ
    xor r9d, r9d
    call .Lsup_probe_clock_op
    test rax, rax
    jnz .Lsup_probe_done
    mov eax, 42                      // CPU_READ
    mov r9d, 5
    call .Lsup_probe_clock_op
    ret
.Lsup_probe_clock_op:
    mov r10, rax                     // syscall number
    xor edi, edi
    xor esi, esi
    mov edx, 8
    mov rax, r10
    int 0x80
    cmp rax, -9
    jne .Lsup_probe_c1
    mov rdi, r8
    xor esi, esi
    mov edx, 8
    mov rax, r10
    int 0x80
    cmp rax, -14
    jne .Lsup_probe_c2
    mov rdi, r8
    mov rsi, -1
    mov edx, 8
    mov rax, r10
    int 0x80
    cmp rax, -14
    jne .Lsup_probe_c3
    mov rdi, r8
    lea rsi, [rip + cathedral_kernel_gate]
    mov edx, 8
    mov rax, r10
    int 0x80
    cmp rax, -14
    jne .Lsup_probe_c4
    mov rdi, r8
    xor esi, esi
    mov edx, 7
    mov rax, r10
    int 0x80
    cmp rax, -22
    jne .Lsup_probe_c5
    xor eax, eax
    ret
.Lsup_probe_c1:
    lea rax, [r9 + 1]
    ret
.Lsup_probe_c2:
    lea rax, [r9 + 2]
    ret
.Lsup_probe_c3:
    lea rax, [r9 + 3]
    ret
.Lsup_probe_c4:
    lea rax, [r9 + 4]
    ret
.Lsup_probe_c5:
    lea rax, [r9 + 5]
    ret
.Lsup_probe_fail1:
    mov eax, 1
    ret
.Lsup_probe_fail2:
    mov eax, 2
    ret
.Lsup_probe_fail3:
    mov eax, 3
    ret
.Lsup_probe_fail4:
    mov eax, 4
    ret
.Lsup_probe_invalid:
    mov rax, -22
.Lsup_probe_done:
    ret

// Deliberate syscall-free non-yielding userspace spin for preemption/watchdog labs.
cathedral_spin_forever:
    pause
    jmp cathedral_spin_forever

cathedral_memory_unmap_object:
    map_cache_invalidate_rdi
    xor esi, esi
    xor edx, edx
    mov eax, 61                      // MEMORY_UNMAP_OBJECT
    int 0x80
    ret

// Deliberately invalid null copyout destination for IPC_RECEIVE_MEMORY; only
// the kernel touches it through its checked-copy boundary and returns BAD_ADDRESS.
cathedral_memory_receive_bad_copyout:
    xor esi, esi
    xor edx, edx
    mov eax, 57                      // IPC_RECEIVE_MEMORY
    int 0x80
    ret

cathedral_endpoint_try_receive:
    stage_packet
    mov eax, 86                      // IPC_TRY_RECEIVE_CAP
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 1

cathedral_object_try_receive:
    stage_packet
    mov eax, 58                      // IPC_TRY_RECEIVE_MEMORY
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 1

cathedral_notify_try_receive:
    stage_packet
    mov eax, 87                      // NOTIFY_TRY_RECEIVE
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_packet 1

// Bounded unprivileged spin probe returning low byte of pattern (mirrors ARM64 v31 probe).
cathedral_simd_spin_probe:
    mov rcx, 100000
.Lsimd_x64_spin:
    pause
    dec rcx
    jnz .Lsimd_x64_spin
    movzx eax, dil
    ret

cathedral_notify_signal_all:
    mov esi, 1
    xor edx, edx
    mov eax, 75                      // NOTIFY_SIGNAL
    int 0x80
    ret

cathedral_notify_signal_wait:
    push rbp
    mov rbp, rsp
    sub rsp, 128
    and rsp, -64
    mov rsi, rdi
    mov rdi, rsp
    mov ecx, 4
    rep movsq
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    mov eax, 77                      // NOTIFY_SIGNAL_WAIT
    int 0x80
    mov rsp, rbp
    pop rbp
    ret

cathedral_memory_map_shared:
    xor esi, esi
    xor edx, edx
    mov eax, 83                      // MEMORY_MAP_SHARED
    int 0x80
    test rax, rax
    js .Lmap_sh_done
    xor eax, eax
.Lmap_sh_done:
    ret

// Legacy 176-byte spawn-tree ABI test: poison adjacent 512-byte region with 0xff
// so any arena-sized copy would reject this valid recursive launch.
cathedral_legacy_spawn_tree:
    push rbp
    mov rbp, rsp
    sub rsp, 1024
    and rsp, -512
    mov r8, rdi                      // launch handle
    mov r9, rsi                      // [ep0, ep1, ep2, loan0, loan1]
    mov rdi, rsp
    mov rax, -1
    mov ecx, 64
    rep stosq
    mov rdi, rsp
    xor eax, eax
    mov ecx, 22
    rep stosq
    mov qword ptr [rsp], 2           // argument = 2
    mov qword ptr [rsp + 8], 3       // 3 endpoints
    mov rax, qword ptr [r9]
    mov qword ptr [rsp + 16], rax
    mov rax, qword ptr [r9 + 8]
    mov qword ptr [rsp + 24], rax
    mov rax, qword ptr [r9 + 16]
    mov qword ptr [rsp + 32], rax
    mov qword ptr [rsp + 56], 2      // 2 loans
    mov rax, qword ptr [r9 + 24]
    mov qword ptr [rsp + 64], rax
    mov rax, qword ptr [r9 + 32]
    mov qword ptr [rsp + 72], rax
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    mov eax, 40                      // TASK_SPAWN_TREE
    int 0x80
    mov rsp, rbp
    pop rbp
    ret

// Fixed hostile-pointer / bad-argument kernel boundary probes for channels lab.
// No caller-supplied addresses enter this function; only op (0..=11) and kernel handles.
cathedral_channels_probe:
    mov r8, rsi                      // arg0 (handle)
    mov r9, rdx                      // arg1
    cmp rdi, 0
    je .Lcp_creation
    cmp rdi, 1
    je .Lcp_send
    cmp rdi, 2
    je .Lcp_receive
    cmp rdi, 3
    je .Lcp_resources
    cmp rdi, 4
    je .Lcp_startup
    cmp rdi, 5
    je .Lcp_tree
    cmp rdi, 6
    je .Lcp_notify_create
    cmp rdi, 7
    je .Lcp_notify_send
    cmp rdi, 8
    je .Lcp_notify_receive
    cmp rdi, 9
    je .Lcp_shared_send
    cmp rdi, 10
    je .Lcp_shared_receive
    cmp rdi, 11
    je .Lcp_try_recv_cap
    mov rax, -22
    ret

// Helper: check syscall r10 with addr in rdi (r11==0) or handle r8 + addr in rsi (r11==1)
// across [0, -1, 0x8000207ff8] expecting BAD_ADDRESS (-14). Returns 0 on pass, 1 on fail.
.Lcp_check3:
    xor ecx, ecx
    call .Lcp_one_addr
    test rax, rax
    jnz .Lcp_check3_ret
    mov rcx, -1
    call .Lcp_one_addr
    test rax, rax
    jnz .Lcp_check3_ret
    movabs rcx, 0x8000207ff8
    call .Lcp_one_addr
.Lcp_check3_ret:
    ret
.Lcp_one_addr:
    test r11, r11
    jnz .Lcp_one_h
    mov rdi, rcx
    xor esi, esi
    jmp .Lcp_one_go
.Lcp_one_h:
    mov rdi, r8
    mov rsi, rcx
.Lcp_one_go:
    xor edx, edx
    mov rax, r10
    int 0x80
    cmp rax, -14
    jne .Lcp_one_bad
    xor eax, eax
    ret
.Lcp_one_bad:
    mov eax, 1
    ret

.Lcp_creation:
    xor r11d, r11d
    mov eax, 34                      // IPC_CREATE
    mov r10, rax
    call .Lcp_check3
    test rax, rax
    jnz .Lcp_f1
    mov eax, 41                      // IPC_BUDGET
    mov r10, rax
    call .Lcp_check3
    test rax, rax
    jnz .Lcp_f2
    xor edi, edi
    mov esi, 1
    xor edx, edx
    mov eax, 34                      // IPC_CREATE
    int 0x80
    cmp rax, -22
    jne .Lcp_f3
    xor edi, edi
    mov esi, 1
    xor edx, edx
    mov eax, 41                      // IPC_BUDGET
    int 0x80
    cmp rax, -22
    jne .Lcp_f4
    xor edi, edi
    xor esi, esi
    mov edx, 1
    mov eax, 41                      // IPC_BUDGET
    int 0x80
    cmp rax, -22
    jne .Lcp_f5
    xor eax, eax
    ret

.Lcp_send:
    mov r11d, 1
    mov eax, 36                      // IPC_SEND_CAP
    mov r10, rax
    call .Lcp_check3
    ret

.Lcp_receive:
    mov r11d, 1
    mov eax, 37                      // IPC_RECEIVE_CAP
    mov r10, rax
    call .Lcp_check3
    test rax, rax
    jnz .Lcp_f1
    mov rdi, r8
    lea rsi, [rip + cathedral_kernel_gate]
    xor edx, edx
    mov eax, 37                      // IPC_RECEIVE_CAP
    int 0x80
    cmp rax, -14
    jne .Lcp_f2
    mov rdi, r8
    xor esi, esi
    mov edx, 1
    mov eax, 37                      // IPC_RECEIVE_CAP
    int 0x80
    cmp rax, -22
    jne .Lcp_f3
    xor eax, eax
    ret

.Lcp_resources:
    xor edi, edi
    xor esi, esi
    xor edx, edx
    mov eax, 43                      // RESOURCE_BUDGET
    int 0x80
    cmp rax, -14
    jne .Lcp_f1
    mov rdi, -1
    xor esi, esi
    xor edx, edx
    mov eax, 43                      // RESOURCE_BUDGET
    int 0x80
    cmp rax, -14
    jne .Lcp_f1
    xor edi, edi
    xor esi, esi
    xor edx, edx
    mov eax, 54                      // PHYSICAL_BUDGET
    int 0x80
    cmp rax, -14
    jne .Lcp_f2
    mov rdi, -1
    xor esi, esi
    xor edx, edx
    mov eax, 54                      // PHYSICAL_BUDGET
    int 0x80
    cmp rax, -14
    jne .Lcp_f2
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 44                      // RESOURCE_ASSIGN
    int 0x80
    cmp rax, -14
    jne .Lcp_f3
    mov rdi, r8
    mov rsi, -1
    xor edx, edx
    mov eax, 44                      // RESOURCE_ASSIGN
    int 0x80
    cmp rax, -14
    jne .Lcp_f3
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 71                      // RESOURCE_GROW
    int 0x80
    cmp rax, -14
    jne .Lcp_f4
    mov rdi, r8
    mov rsi, -1
    xor edx, edx
    mov eax, 71                      // RESOURCE_GROW
    int 0x80
    cmp rax, -14
    jne .Lcp_f4
    xor edi, edi
    xor esi, esi
    xor edx, edx
    mov eax, 44                      // RESOURCE_ASSIGN
    int 0x80
    cmp rax, -9
    jne .Lcp_f5
    xor edi, edi
    xor esi, esi
    xor edx, edx
    mov eax, 71                      // RESOURCE_GROW
    int 0x80
    cmp rax, -9
    jne .Lcp_f6
    mov rdi, r8
    xor esi, esi
    mov edx, 1
    mov eax, 71                      // RESOURCE_GROW
    int 0x80
    cmp rax, -22
    jne .Lcp_f7
    mov rdi, r8
    xor esi, esi
    mov edx, 1
    mov eax, 44                      // RESOURCE_ASSIGN
    int 0x80
    cmp rax, -22
    jne .Lcp_f8
    xor eax, eax
    ret

.Lcp_startup:
    mov r11d, 1
    mov eax, 38                      // TASK_SPAWN_WITH
    mov r10, rax
    call .Lcp_check3
    test rax, rax
    jnz .Lcp_f1
    xor r11d, r11d
    mov eax, 39                      // TASK_ENVIRONMENT
    mov r10, rax
    call .Lcp_check3
    test rax, rax
    jnz .Lcp_f2
    lea rdi, [rip + cathedral_kernel_gate]
    xor esi, esi
    xor edx, edx
    mov eax, 39                      // TASK_ENVIRONMENT
    int 0x80
    cmp rax, -14
    jne .Lcp_f3
    xor edi, edi
    mov esi, 1
    xor edx, edx
    mov eax, 39                      // TASK_ENVIRONMENT
    int 0x80
    cmp rax, -22
    jne .Lcp_f4
    mov rdi, r8
    xor esi, esi
    mov edx, 1
    mov eax, 38                      // TASK_SPAWN_WITH
    int 0x80
    cmp rax, -22
    jne .Lcp_f5
    xor eax, eax
    ret

.Lcp_tree:
    mov r11d, 1
    mov eax, 40                      // TASK_SPAWN_TREE
    mov r10, rax
    call .Lcp_check3
    test rax, rax
    jnz .Lcp_f1
    mov rdi, r8
    xor esi, esi
    mov edx, 1
    mov eax, 40                      // TASK_SPAWN_TREE
    int 0x80
    cmp rax, -22
    jne .Lcp_f2
    xor eax, eax
    ret

.Lcp_notify_create:
    mov edi, 1
    xor esi, esi
    xor edx, edx
    mov eax, 73                      // NOTIFY_CREATE
    int 0x80
    ret

.Lcp_notify_send:
    mov rdi, r8
    mov esi, 1
    xor edx, edx
    mov eax, 79                      // NOTIFY_SEND
    int 0x80
    ret

.Lcp_notify_receive:
    mov rdi, r8
    mov esi, 1
    xor edx, edx
    mov eax, 80                      // NOTIFY_RECEIVE
    int 0x80
    ret

.Lcp_shared_send:
    mov rdi, r8
    mov esi, 1
    xor edx, edx
    mov eax, 84                      // IPC_SEND_SHARED
    int 0x80
    ret

.Lcp_shared_receive:
    mov rdi, r8
    mov esi, 1
    xor edx, edx
    mov eax, 85                      // IPC_RECEIVE_SHARED
    int 0x80
    ret

.Lcp_try_recv_cap:
    mov rdi, r8
    xor esi, esi
    xor edx, edx
    mov eax, 86                      // IPC_TRY_RECEIVE_CAP
    int 0x80
    cmp rax, -14
    jne .Lcp_f1
    mov rdi, r8
    xor esi, esi
    mov edx, 1
    mov eax, 86                      // IPC_TRY_RECEIVE_CAP
    int 0x80
    cmp rax, -22
    jne .Lcp_f2
    xor eax, eax
    ret

.Lcp_f1:
    mov eax, 1
    ret
.Lcp_f2:
    mov eax, 2
    ret
.Lcp_f3:
    mov eax, 3
    ret
.Lcp_f4:
    mov eax, 4
    ret
.Lcp_f5:
    mov eax, 5
    ret
.Lcp_f6:
    mov eax, 6
    ret
.Lcp_f7:
    mov eax, 7
    ret
.Lcp_f8:
    mov eax, 8
    ret

cathedral_matrix_install:
    mov r8, rdi
    mov rdi, rsi
    stage_buffer
    mov eax, 93                      // TASK_MATRIX_INSTALL
    mov rdi, r8
    mov rsi, rsp
    xor edx, edx
    int 0x80
    finish_buffer 0

cathedral_matrix_connector:
    stage_buffer
    mov eax, 94                      // TASK_MATRIX_CONNECTOR
    mov rdi, rsp
    xor esi, esi
    xor edx, edx
    int 0x80
    finish_buffer 1

cathedral_task_suspend:
    mov eax, 95                      // TASK_SUSPEND
    xor esi, esi
    xor edx, edx
    int 0x80
    ret

cathedral_task_resume:
    mov eax, 96                      // TASK_RESUME
    xor esi, esi
    xor edx, edx
    int 0x80
    ret





