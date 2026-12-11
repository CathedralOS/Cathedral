// AAPCS64 entry into the compiled Omega Program export. The kernel supplies a
// 16-byte-aligned stack with no return address. No Rust startup or allocator.
.section .text._start,"ax",@progbits
.global _start
.type _start,%function
_start:
    mov x29, xzr
    adrp x2, cathedral_kernel_gate
    add x2, x2, :lo12:cathedral_kernel_gate
    bl omega_app_step
    mov x1, xzr
    mov x2, xzr
    mov x8, #2                       // EXIT
    svc #0
    brk #0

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

// Copy `count` 8-byte words from `src` to `dst` using scratch x14, x15, x16.
.macro copy_words dst, src, count
    mov x14, \src
    mov x15, \dst
    mov x16, #\count
1:
    ldr x17, [x14], #8
    str x17, [x15], #8
    subs x16, x16, #1
    b.ne 1b
.endm

// Stage one 64-byte (8-word) buffer at a 64-byte-aligned page-contained stack slot.
// Expects caller buffer pointer in `bufreg`; preserves pointer in x12.
.macro stage_buffer bufreg
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    sub x13, sp, #128
    and x13, x13, #-64
    mov sp, x13
    mov x12, \bufreg
    copy_words sp, x12, 8
.endm

.macro finish_buffer output
    .if \output
        copy_words x12, sp, 8
    .endif
    mov sp, x29
    ldp x29, x30, [sp], #16
    ret
.endm

// Stage one 80-byte (10-word) typed packet at a 128-byte-aligned stack slot.
// Expects endpoint in x0, caller packet pointer in x1; saves endpoint in x11, ptr in x12.
.macro stage_packet
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    sub x13, sp, #256
    and x13, x13, #-128
    mov sp, x13
    mov x11, x0
    mov x12, x1
    copy_words sp, x12, 10
.endm

.macro finish_packet output
    .if \output
        copy_words x12, sp, 10
    .endif
    mov sp, x29
    ldp x29, x30, [sp], #16
    ret
.endm

cathedral_yield:
    mov x0, xzr
    mov x1, xzr
    mov x2, xzr
    mov x8, #1                       // YIELD
    svc #0
    ret

cathedral_environment:
    stage_buffer x0
    mov x0, sp
    mov x1, xzr
    mov x2, xzr
    mov x8, #39                      // TASK_ENVIRONMENT
    svc #0
    finish_buffer 1

cathedral_channel:
    stage_buffer x0
    mov x0, sp
    mov x1, xzr
    mov x2, xzr
    mov x8, #34                      // IPC_CREATE
    svc #0
    finish_buffer 1

cathedral_send:
    mov x10, x0                      // handle
    mov x11, x2                      // bytes
    stage_buffer x1
    mov x0, x10
    mov x1, sp
    mov x2, x11
    mov x8, #4                       // IPC_SEND
    svc #0
    finish_buffer 0

cathedral_receive:
    mov x10, x0                      // handle
    stage_buffer x1
    mov x0, x10
    mov x1, sp
    mov x2, #64
    mov x8, #5                       // IPC_RECEIVE
    svc #0
    finish_buffer 1

cathedral_close:
    mov x1, xzr
    mov x2, xzr
    mov x8, #35                      // IPC_CLOSE
    svc #0
    ret

cathedral_write:
    mov x11, x1                      // bytes
    stage_buffer x0
    mov x0, sp
    mov x1, x11
    mov x2, xzr
    mov x8, #0                       // WRITE
    svc #0
    finish_buffer 0

cathedral_clock:
    mov x0, xzr
    mov x1, xzr
    mov x2, xzr
    mov x8, #15                      // CLOCK_HANDLE
    svc #0
    ret

cathedral_clock_read:
    mov x10, x0                      // handle
    stage_buffer x1
    mov x0, x10
    mov x1, sp
    mov x2, #8
    mov x8, #12                      // CLOCK_READ
    svc #0
    finish_buffer 1

cathedral_clock_stamp:
    mov x10, x0                      // handle
    stage_buffer x1
    mov x0, x10
    mov x1, sp
    mov x2, #24
    mov x8, #12                      // CLOCK_READ
    svc #0
    finish_buffer 1

cathedral_wait:
    mov x10, x1                      // count
    mov x11, x2                      // deadline
    stage_buffer x0
    mov x0, sp
    mov x1, x10
    mov x2, x11
    mov x8, #68                      // EVENT_WAIT
    svc #0
    finish_buffer 0

cathedral_memory_allocate:
cathedral_memory_allocate_raw:
    mov x1, xzr
    mov x2, xzr
    mov x8, #27                      // MEMORY_ALLOCATE
    svc #0
    ret

cathedral_memory_share:
    mov x1, xzr
    mov x2, xzr
    mov x8, #82                      // MEMORY_SHARE_MUTABLE
    svc #0
    ret

cathedral_memory_release:
    mov x1, xzr
    mov x2, xzr
    mov x8, #29                      // MEMORY_RELEASE
    svc #0
    ret

// Shared and sealed word access with handle and bounds re-authentication on every call.
.macro shared_words write, sealed=0
    mov x9, x0                       // local memory authority
    mov x10, x1                      // first word
    mov x11, x2                      // borrowed private array
    mov x12, x3                      // word count
    cbz x12, .Linvalid\@
    cmp x12, #8
    b.hi .Linvalid\@
    .if \write
        mov x0, x9
        mov x1, xzr
        mov x2, xzr
        mov x8, #82                  // MEMORY_SHARE_MUTABLE
        svc #0
        cbz x0, .Lowner\@
        cmn x0, #16                  // BUSY (-16)
        b.ne .Ldone\@
    .Lowner\@:
    .endif
    mov x0, x9
    mov x1, xzr
    mov x2, xzr
    mov x8, #32                      // MEMORY_PAGES
    svc #0
    tbnz x0, #63, .Ldone\@
    cmp x0, #512
    b.hi .Linvalid\@
    lsl x0, x0, #9                   // 512 words/page
    adds x13, x10, x12
    b.cs .Linvalid\@
    cmp x13, x0
    b.hi .Linvalid\@
    mov x0, x9
    mov x1, xzr
    mov x2, xzr
    .if \sealed
        mov x8, #60                  // MEMORY_MAP_OBJECT
    .else
        mov x8, #83                  // MEMORY_MAP_SHARED
    .endif
    svc #0
    tbnz x0, #63, .Ldone\@
    add x0, x0, x10, lsl #3
    mov x13, xzr
.Lword\@:
    .if \write
        ldr x14, [x11, x13, lsl #3]
        add x15, x0, x13, lsl #3
        stlr x14, [x15]
    .else
        add x15, x0, x13, lsl #3
        ldar x14, [x15]
        str x14, [x11, x13, lsl #3]
    .endif
    add x13, x13, #1
    cmp x13, x12
    b.ne .Lword\@
    mov x0, xzr
    ret
.Linvalid\@:
    mov x0, #-22
.Ldone\@:
    ret
.endm

cathedral_shared_read:
    shared_words 0
cathedral_shared_write:
    shared_words 1
cathedral_object_read:
    shared_words 0, 1

cathedral_shared_send:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #84                      // IPC_SEND_SHARED
    svc #0
    finish_packet 0

cathedral_shared_receive:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #85                      // IPC_RECEIVE_SHARED
    svc #0
    finish_packet 1

cathedral_notify_create:
    stage_buffer x0
    mov x0, sp
    mov x1, xzr
    mov x2, xzr
    mov x8, #73                      // NOTIFY_CREATE
    svc #0
    finish_buffer 1

cathedral_notify_drop:
    mov x1, xzr
    mov x2, xzr
    mov x8, #74                      // NOTIFY_DROP
    svc #0
    ret

cathedral_notify_signal:
    mov x1, xzr
    mov x2, xzr
    mov x8, #75                      // NOTIFY_SIGNAL
    svc #0
    ret

cathedral_notify_wait:
    mov x8, #76                      // NOTIFY_WAIT
    svc #0
    ret

cathedral_notify_control:
    mov x2, xzr
    mov x8, #78                      // NOTIFY_CONTROL
    svc #0
    ret

cathedral_notify_send:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #79                      // NOTIFY_SEND
    svc #0
    finish_packet 0

cathedral_notify_receive:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #80                      // NOTIFY_RECEIVE
    svc #0
    finish_packet 1

cathedral_bootstrap:
    mov x1, xzr
    mov x2, xzr
    mov x8, #3                       // IPC_HANDLE
    svc #0
    ret

cathedral_endpoint_receive:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #37                      // IPC_RECEIVE_CAP
    svc #0
    finish_packet 1

cathedral_object_create:
    cbz x1, .Lobj_cr_inv
    cmp x1, #16384
    b.hi .Lobj_cr_inv
    mov x10, x0                      // source
    mov x11, x1                      // byte count
    add x0, x11, #4095
    lsr x0, x0, #12
    mov x1, xzr
    mov x2, xzr
    mov x8, #27                      // MEMORY_ALLOCATE
    svc #0
    tbnz x0, #63, .Lobj_cr_ret
    mov x12, x0                      // handle
    mov x8, #28                      // MEMORY_ADDRESS
    svc #0
    tbnz x0, #63, .Lobj_cr_rel
    mov x13, x0
    mov x14, x10
    mov x15, x11
.Lobj_cr_cp:
    ldrb w16, [x14], #1
    strb w16, [x13], #1
    subs x15, x15, #1
    b.ne .Lobj_cr_cp
    mov x0, x12
    mov x1, xzr
    mov x2, xzr
    mov x8, #59                      // MEMORY_FREEZE
    svc #0
    cbnz x0, .Lobj_cr_rel
    mov x0, x12
    mov x8, #61                      // MEMORY_UNMAP_OBJECT
    svc #0
    cbnz x0, .Lobj_cr_rel
    mov x0, x12
    ret
.Lobj_cr_rel:
    mov x10, x0
    mov x0, x12
    mov x1, xzr
    mov x2, xzr
    mov x8, #29                      // MEMORY_RELEASE
    svc #0
    mov x0, x10
.Lobj_cr_ret:
    ret
.Lobj_cr_inv:
    mov x0, #-22
    ret

cathedral_object_send:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #56                      // IPC_SEND_MEMORY
    svc #0
    finish_packet 0

cathedral_object_receive:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #57                      // IPC_RECEIVE_MEMORY
    svc #0
    finish_packet 1

cathedral_private_write:
    cbz x3, .Lpriv_w_inv
    cmp x3, #8192
    b.hi .Lpriv_w_inv
    b .Lpriv_w_common

cathedral_private_write_bytes:
    cbz x3, .Lpriv_w_inv
    cmp x3, #4096
    b.hi .Lpriv_w_inv
.Lpriv_w_common:
    mov x9, x0                       // handle
    mov x10, x1                      // byte offset
    mov x11, x2                      // source
    mov x12, x3                      // byte count
    mov x1, xzr
    mov x2, xzr
    mov x8, #32                      // MEMORY_PAGES
    svc #0
    tbnz x0, #63, .Lpriv_w_done
    cmp x0, #512
    b.hi .Lpriv_w_inv
    lsl x0, x0, #12
    adds x13, x10, x12
    b.cs .Lpriv_w_inv
    cmp x13, x0
    b.hi .Lpriv_w_inv
    mov x0, x9
    mov x1, xzr
    mov x2, xzr
    mov x8, #88                      // MEMORY_PRIVATE_ADDRESS
    svc #0
    tbnz x0, #63, .Lpriv_w_done
    add x13, x0, x10
    mov x14, x11
    mov x15, x12
.Lpriv_w_cp:
    ldrb w16, [x14], #1
    strb w16, [x13], #1
    subs x15, x15, #1
    b.ne .Lpriv_w_cp
    mov x0, xzr
    ret
.Lpriv_w_inv:
    mov x0, #-22
.Lpriv_w_done:
    ret

cathedral_object_freeze:
    mov x9, x0
    mov x1, xzr
    mov x2, xzr
    mov x8, #59                      // MEMORY_FREEZE
    svc #0
    cbnz x0, .Lfreeze_done
    mov x0, x9
    mov x1, xzr
    mov x2, xzr
    mov x8, #61                      // MEMORY_UNMAP_OBJECT
    svc #0
.Lfreeze_done:
    ret

cathedral_wait_many:
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    sub x13, sp, #2048
    and x13, x13, #-1024
    mov sp, x13
    mov x10, x1                      // count
    mov x11, x2                      // deadline
    copy_words sp, x0, 96
    mov x0, sp
    mov x1, x10
    mov x2, x11
    mov x8, #68                      // EVENT_WAIT
    svc #0
    mov sp, x29
    ldp x29, x30, [sp], #16
    ret

cathedral_launch_at:
    mov x1, xzr
    mov x2, xzr
    mov x8, #7                       // TASK_LAUNCH
    svc #0
    ret

cathedral_launch_port:
    mov x1, xzr
    mov x2, xzr
    mov x8, #49                      // TASK_LAUNCH_PORT
    svc #0
    ret

cathedral_task_connect:
    mov x1, xzr
    mov x2, xzr
    mov x8, #11                      // TASK_CONNECT
    svc #0
    ret

cathedral_task_cancel:
    mov x1, xzr
    mov x2, xzr
    mov x8, #13                      // TASK_CANCEL
    svc #0
    ret

cathedral_task_wait:
    mov x10, x0                      // child
    stage_buffer x1
    mov x0, x10
    mov x1, sp
    mov x2, #40
    mov x8, #9                       // TASK_WAIT
    svc #0
    finish_buffer 1

cathedral_endpoint_send:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #36                      // IPC_SEND_CAP
    svc #0
    finish_packet 0

cathedral_resource_budget:
    stage_buffer x0
    mov x0, sp
    mov x1, xzr
    mov x2, xzr
    mov x8, #43                      // RESOURCE_BUDGET
    svc #0
    finish_buffer 1

cathedral_notification_budget:
    stage_buffer x0
    mov x0, sp
    mov x1, xzr
    mov x2, xzr
    mov x8, #81                      // NOTIFY_BUDGET
    svc #0
    finish_buffer 1

cathedral_link_handle:
    mov x1, xzr
    mov x2, xzr
    mov x8, #21                      // LINK_HANDLE
    svc #0
    ret

cathedral_link_connect:
    mov x1, xzr
    mov x2, xzr
    mov x8, #22                      // LINK_CONNECT
    svc #0
    ret

cathedral_memory_pages:
    mov x1, xzr
    mov x2, xzr
    mov x8, #32                      // MEMORY_PAGES
    svc #0
    ret

cathedral_memory_map_object:
    mov x1, xzr
    mov x2, xzr
    mov x8, #60                      // MEMORY_MAP_OBJECT
    svc #0
    tbnz x0, #63, .Lmap_obj_done
    mov x0, xzr
.Lmap_obj_done:
    ret

cathedral_legacy_shared_accept:
    mov x2, xzr
    mov x8, #31                      // MEMORY_MAP
    svc #0
    ret

cathedral_legacy_shared_read_bytes:
    cbz x3, .Lleg_rd_ok
    cmp x3, #2048
    b.hi .Lleg_rd_inv
    mov x9, x0                       // handle
    mov x10, x1                      // byte offset
    mov x11, x2                      // dst
    mov x12, x3                      // byte count
    mov x1, xzr
    mov x2, xzr
    mov x8, #32                      // MEMORY_PAGES
    svc #0
    tbnz x0, #63, .Lleg_rd_done
    cmp x0, #512
    b.hi .Lleg_rd_inv
    lsl x0, x0, #12
    adds x13, x10, x12
    b.cs .Lleg_rd_inv
    cmp x13, x0
    b.hi .Lleg_rd_inv
    mov x0, x9
    mov x1, xzr
    mov x2, xzr
    mov x8, #28                      // MEMORY_ADDRESS
    svc #0
    tbnz x0, #63, .Lleg_rd_done
    add x13, x0, x10
    mov x14, x11
    mov x15, x12
.Lleg_rd_cp:
    ldrb w16, [x13], #1
    strb w16, [x14], #1
    subs x15, x15, #1
    b.ne .Lleg_rd_cp
.Lleg_rd_ok:
    mov x0, xzr
.Lleg_rd_done:
    ret
.Lleg_rd_inv:
    mov x0, #-22
    ret

cathedral_object_read_bytes:
    cbz x3, .Lobj_rd_inv
    cmp x3, #4096
    b.hi .Lobj_rd_inv
    mov x9, x0                       // handle
    mov x10, x1                      // byte offset
    mov x11, x2                      // dst
    mov x12, x3                      // byte count
    mov x1, xzr
    mov x2, xzr
    mov x8, #32                      // MEMORY_PAGES
    svc #0
    tbnz x0, #63, .Lobj_rd_done
    cmp x0, #512
    b.hi .Lobj_rd_inv
    lsl x0, x0, #12
    adds x13, x10, x12
    b.cs .Lobj_rd_inv
    cmp x13, x0
    b.hi .Lobj_rd_inv
    mov x0, x9
    mov x1, xzr
    mov x2, xzr
    mov x8, #60                      // MEMORY_MAP_OBJECT
    svc #0
    tbnz x0, #63, .Lobj_rd_done
    add x13, x0, x10
    mov x14, x11
    mov x15, x12
.Lobj_rd_cp:
    ldrb w16, [x13], #1
    strb w16, [x14], #1
    subs x15, x15, #1
    b.ne .Lobj_rd_cp
    mov x0, xzr
    ret
.Lobj_rd_inv:
    mov x0, #-22
.Lobj_rd_done:
    ret

cathedral_legacy_shared_seal:
    mov x2, xzr
    mov x8, #30                      // MEMORY_SEAL
    svc #0
    ret

cathedral_task_spawn:
    mov x2, xzr
    mov x8, #8                       // TASK_SPAWN
    svc #0
    ret

cathedral_task_port:
    mov x1, xzr
    mov x2, xzr
    mov x8, #10                      // TASK_PORT
    svc #0
    ret

cathedral_ipc_revoke:
    mov x1, xzr
    mov x2, xzr
    mov x8, #6                       // IPC_REVOKE
    svc #0
    ret

cathedral_memory_address:
    mov x1, xzr
    mov x2, xzr
    mov x8, #28                      // MEMORY_ADDRESS
    svc #0
    ret

cathedral_memory_raw_fill:
    mov x9, x0                       // handle
    mov x10, x1                      // byte_val
    mov x11, x2                      // head_only
    mov x1, xzr
    mov x2, xzr
    mov x8, #28                      // MEMORY_ADDRESS
    svc #0
    tbnz x0, #63, .Lraw_f_done
    mov x12, x0                      // base
    cbnz x11, .Lraw_f_head
    mov x0, x9
    mov x1, xzr
    mov x2, xzr
    mov x8, #32                      // MEMORY_PAGES
    svc #0
    tbnz x0, #63, .Lraw_f_done
    cmp x0, #512
    b.hi .Lraw_f_inv
    lsl x13, x0, #12
    b .Lraw_f_go
.Lraw_f_head:
    mov x13, #64
.Lraw_f_go:
    mov x14, x12
.Lraw_f_loop:
    strb w10, [x14], #1
    subs x13, x13, #1
    b.ne .Lraw_f_loop
    mov x0, xzr
    ret
.Lraw_f_inv:
    mov x0, #-22
.Lraw_f_done:
    ret

cathedral_memory_raw_check:
    mov x9, x0                       // handle
    mov x10, x1                      // byte_val
    mov x11, x2                      // head_only
    mov x1, xzr
    mov x2, xzr
    mov x8, #28                      // MEMORY_ADDRESS
    svc #0
    tbnz x0, #63, .Lraw_c_done
    mov x12, x0                      // base
    cbnz x11, .Lraw_c_head
    mov x0, x9
    mov x1, xzr
    mov x2, xzr
    mov x8, #32                      // MEMORY_PAGES
    svc #0
    tbnz x0, #63, .Lraw_c_done
    cmp x0, #512
    b.hi .Lraw_c_inv
    lsl x13, x0, #12
    b .Lraw_c_go
.Lraw_c_head:
    mov x13, #64
.Lraw_c_go:
    and w10, w10, #0xff
    mov x14, x12
.Lraw_c_loop:
    ldrb w15, [x14], #1
    cmp w15, w10
    b.ne .Lraw_c_mis
    subs x13, x13, #1
    b.ne .Lraw_c_loop
    mov x0, xzr
    ret
.Lraw_c_mis:
    mov x0, #-5
    ret
.Lraw_c_inv:
    mov x0, #-22
.Lraw_c_done:
    ret

// Deliberately forbidden EL0 memory probe for disposable fault workers:
//   mode 1: write byte at addr
//   mode 2: execute (branch-with-link) addr
//   other:  read byte at addr
// Falls through to brk #0 if the access unexpectedly succeeds.
cathedral_memory_fault_probe:
    cmp x1, #1
    b.eq .Lfault_write
    cmp x1, #2
    b.eq .Lfault_exec
    ldrb w9, [x0]
    brk #0
.Lfault_write:
    mov w9, #1
    strb w9, [x0]
    brk #0
.Lfault_exec:
    blr x0
    brk #0

cathedral_memory_unmap_object:
    mov x1, xzr
    mov x2, xzr
    mov x8, #61                      // MEMORY_UNMAP_OBJECT
    svc #0
    ret

cathedral_memory_receive_bad_copyout:
    mov x1, xzr
    mov x2, xzr
    mov x8, #57                      // IPC_RECEIVE_MEMORY
    svc #0
    ret

cathedral_endpoint_try_receive:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #86                      // IPC_TRY_RECEIVE_CAP
    svc #0
    finish_packet 1

cathedral_object_try_receive:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #58                      // IPC_TRY_RECEIVE_MEMORY
    svc #0
    finish_packet 1

cathedral_notify_try_receive:
    stage_packet
    mov x0, x11
    mov x1, sp
    mov x2, xzr
    mov x8, #87                      // NOTIFY_TRY_RECEIVE
    svc #0
    finish_packet 1

// Bounded unprivileged SIMD retention probe across real timer preemptions:
// loads `pattern` (low 8 bits of x0) into v31, spins 10_000_000 iterations,
// and returns the byte read back from v31.b[15].
cathedral_simd_spin_probe:
    dup v31.16b, w0
    movz x9, #0x9680
    movk x9, #0x0098, lsl #16        // 10_000_000 = 0x00989680
.Lsimd_spin:
    subs x9, x9, #1
    b.ne .Lsimd_spin
    umov w0, v31.b[15]
    ret

cathedral_notify_signal_all:
    mov x1, #1
    mov x2, xzr
    mov x8, #75                      // NOTIFY_SIGNAL
    svc #0
    ret

cathedral_notify_signal_wait:
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    sub x13, sp, #128
    and x13, x13, #-64
    mov sp, x13
    copy_words sp, x0, 4
    mov x0, sp
    mov x1, xzr
    mov x2, xzr
    mov x8, #77                      // NOTIFY_SIGNAL_WAIT
    svc #0
    mov sp, x29
    ldp x29, x30, [sp], #16
    ret

cathedral_memory_map_shared:
    mov x1, xzr
    mov x2, xzr
    mov x8, #83                      // MEMORY_MAP_SHARED
    svc #0
    tbnz x0, #63, .Lmap_sh_done
    mov x0, xzr
.Lmap_sh_done:
    ret

// Remaining x86-specific or desktop-only slots not exercised by ARM64 labs yet.
cathedral_spawn_tree:
cathedral_image_at:
cathedral_image_from_object:
cathedral_image_release:
cathedral_task_reserve:
cathedral_task_release:
cathedral_pool_assign:
cathedral_image_allow:
cathedral_cpu_assign:
cathedral_physical_assign:
cathedral_resource_assign:
cathedral_resource_grow:
cathedral_physical_budget:
cathedral_pool_available:
cathedral_spawn_begin:
cathedral_spawn_result:
cathedral_task_cancel_begin:
cathedral_task_try_wait:
cathedral_keyboard_read:
cathedral_keyboard_write:
cathedral_keyboard_read_until:
cathedral_input_virtual_pointer:
cathedral_display_info:
cathedral_display_write_row:
cathedral_display_read_pixel:
cathedral_disk_register_read:
cathedral_disk_register_write:
cathedral_disk_transfer:
cathedral_write_bytes:
cathedral_object_read_pixels:
cathedral_ipc_budget:
cathedral_task_executable:
cathedral_ipc_wait_many:
cathedral_physical_budget_probe:
cathedral_task_reserve_probe:
cathedral_task_wait_until:
cathedral_display_probe:
cathedral_device_op:
cathedral_device_event_probe:
cathedral_ipc_receive_until:
cathedral_ipc_probe:
cathedral_memory_copyout_probe:
cathedral_cpu_read:
cathedral_task_spawn_with:
cathedral_supervision_probe:
cathedral_spin_forever:
cathedral_matrix_install:
    mov x10, x0
    stage_buffer x1
    mov x0, x10
    mov x1, sp
    mov x2, xzr
    mov x8, #93                      // TASK_MATRIX_INSTALL
    svc #0
    finish_buffer 0

cathedral_matrix_connector:
    stage_buffer x0
    mov x0, sp
    mov x1, xzr
    mov x2, xzr
    mov x8, #94                      // TASK_MATRIX_CONNECTOR
    svc #0
    finish_buffer 1

cathedral_task_suspend:
    mov x1, xzr
    mov x2, xzr
    mov x8, #95                      // TASK_SUSPEND
    svc #0
    ret

cathedral_task_resume:
    mov x1, xzr
    mov x2, xzr
    mov x8, #96                      // TASK_RESUME
    svc #0
    ret

cathedral_channels_probe:
cathedral_legacy_spawn_tree:
    mov x0, #-22
    ret
