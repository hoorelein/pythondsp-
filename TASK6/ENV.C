 /*
 * fault_handler.c
 *
 *  Created on: Oct 12, 2022
 *      Author: HP
 */

#include "trap.h"
#include <kern/proc/user_environment.h>
#include <kern/cpu/sched.h>
#include <kern/cpu/cpu.h>
#include <kern/disk/pagefile_manager.h>
#include <kern/mem/memory_manager.h>
#include <kern/mem/kheap.h>

//2014 Test Free(): Set it to bypass the PAGE FAULT on an instruction with this length and continue executing the next one
// 0 means don't bypass tقولhe PAGE FAULT
uint8 bypassInstrLength = 0;

//===============================
// REPLACEMENT STRATEGIES
//===============================
//2020
void setPageReplacmentAlgorithmLRU(int LRU_TYPE)
{
	assert(LRU_TYPE == PG_REP_LRU_TIME_APPROX || LRU_TYPE == PG_REP_LRU_LISTS_APPROX);
	_PageRepAlgoType = LRU_TYPE ;
}
void setPageReplacmentAlgorithmCLOCK(){_PageRepAlgoType = PG_REP_CLOCK;}
void setPageReplacmentAlgorithmFIFO(){_PageRepAlgoType = PG_REP_FIFO;}
void setPageReplacmentAlgorithmModifiedCLOCK(){_PageRepAlgoType = PG_REP_MODIFIEDCLOCK;}
/*2018*/ void setPageReplacmentAlgorithmDynamicLocal(){_PageRepAlgoType = PG_REP_DYNAMIC_LOCAL;}
/*2021*/ void setPageReplacmentAlgorithmNchanceCLOCK(int PageWSMaxSweeps){_PageRepAlgoType = PG_REP_NchanceCLOCK;  page_WS_max_sweeps = PageWSMaxSweeps;}
/*2024*/ void setFASTNchanceCLOCK(bool fast){ FASTNchanceCLOCK = fast; };
/*2025*/ void setPageReplacmentAlgorithmOPTIMAL(){ _PageRepAlgoType = PG_REP_OPTIMAL; };

//2020
uint32 isPageReplacmentAlgorithmLRU(int LRU_TYPE){return _PageRepAlgoType == LRU_TYPE ? 1 : 0;}
uint32 isPageReplacmentAlgorithmCLOCK(){if(_PageRepAlgoType == PG_REP_CLOCK) return 1; return 0;}
uint32 isPageReplacmentAlgorithmFIFO(){if(_PageRepAlgoType == PG_REP_FIFO) return 1; return 0;}
uint32 isPageReplacmentAlgorithmModifiedCLOCK(){if(_PageRepAlgoType == PG_REP_MODIFIEDCLOCK) return 1; return 0;}
/*2018*/ uint32 isPageReplacmentAlgorithmDynamicLocal(){if(_PageRepAlgoType == PG_REP_DYNAMIC_LOCAL) return 1; return 0;}
/*2021*/ uint32 isPageReplacmentAlgorithmNchanceCLOCK(){if(_PageRepAlgoType == PG_REP_NchanceCLOCK) return 1; return 0;}
/*2021*/ uint32 isPageReplacmentAlgorithmOPTIMAL(){if(_PageRepAlgoType == PG_REP_OPTIMAL) return 1; return 0;}

//===============================
// PAGE BUFFERING
//===============================
void enableModifiedBuffer(uint32 enableIt){_EnableModifiedBuffer = enableIt;}
uint8 isModifiedBufferEnabled(){  return _EnableModifiedBuffer ; }

void enableBuffering(uint32 enableIt){_EnableBuffering = enableIt;}
uint8 isBufferingEnabled(){  return _EnableBuffering ; }

void setModifiedBufferLength(uint32 length) { _ModifiedBufferLength = length;}
uint32 getModifiedBufferLength() { return _ModifiedBufferLength;}

//===============================
// FAULT HANDLERS
//===============================

//==================
// [0] INIT HANDLER:
//==================
void fault_handler_init()
{
	//setPageReplacmentAlgorithmLRU(PG_REP_LRU_LISTS_APPROX);
	setPageReplacmentAlgorithmFIFO();
}
//==================
// [1] MAIN HANDLER:
//==================
/*2022*/
uint32 last_eip = 0;
uint32 before_last_eip = 0;
uint32 last_fault_va = 0;
uint32 before_last_fault_va = 0;
int8 num_repeated_fault  = 0;
extern uint32 sys_calculate_free_frames() ;

struct Env* last_faulted_env = NULL;
void fault_handler(struct Trapframe *tf)
{
	/******************************************************/
	// Read processor's CR2 register to find the faulting address
	uint32 fault_va = rcr2();
	//cprintf("************Faulted VA = %x************\n", fault_va);
	//	print_trapframe(tf);
	/******************************************************/

	//If same fault va for 3 times, then panic
	//UPDATE: 3 FAULTS MUST come from the same environment (or the kernel)
	struct Env* cur_env = get_cpu_proc();

	if (last_fault_va == fault_va && last_faulted_env == cur_env)
	{
		num_repeated_fault++ ;
		if (num_repeated_fault == 3)
		{
			print_trapframe(tf);
			panic("Failed to handle fault! fault @ at va = %x from eip = %x causes va (%x) to be faulted for 3 successive times\n", before_last_fault_va, before_last_eip, fault_va);
		}
	}
	else
	{
		before_last_fault_va = last_fault_va;
		before_last_eip = last_eip;
		num_repeated_fault = 0;
	}
	last_eip = (uint32)tf->tf_eip;
	last_fault_va = fault_va ;
	last_faulted_env = cur_env;
	/******************************************************/

	//2017: Check stack overflow for Kernel
	int userTrap = 0;
	if ((tf->tf_cs & 3) == 3) {
		userTrap = 1;
	}

	if (!userTrap)
	{
		struct CpuInfo* c = mycpu();
		//cprintf("trap from KERNEL\n");
		if (cur_env && fault_va >= (uint32)cur_env->kstack && fault_va < (uint32)cur_env->kstack + PAGE_SIZE)
			panic("User Kernel Stack: overflow exception!");
		else if (fault_va >= (uint32)c->stack && fault_va < (uint32)c->stack + PAGE_SIZE)
			panic("Sched Kernel Stack of CPU #%d: overflow exception!", c - cpus);
#if USE_KHEAP
		if (fault_va >= KERNEL_HEAP_MAX)
			panic("Kernel: heap overflow exception!");
#endif
	}
	//2017: Check stack underflow for User
	else
	{
		//cprintf("trap from USER\n");
		if (fault_va >= USTACKTOP && fault_va < USER_TOP)
			panic("User: stack underflow exception!");
	}

	//get a pointer to the environment that caused the fault at runtime
	struct Env* faulted_env = cur_env;
	if (faulted_env == NULL)
	{
		cprintf("\nFaulted VA = %x\n", fault_va);
		print_trapframe(tf);
		panic("faulted env == NULL!");
	}
	//check the faulted address, is it a table or not ?
	//If the directory entry of the faulted address is NOT PRESENT then
	if ( (faulted_env->env_page_directory[PDX(fault_va)] & PERM_PRESENT) != PERM_PRESENT)
	{
		// we have a table fault =============================================================
		//		cprintf("[%s] user TABLE fault va %08x\n", curenv->prog_name, fault_va);
		//		print_trapframe(tf);

		faulted_env->tableFaultsCounter ++ ;

		//cprintf("table fault @va = %x, from env %s - %d\n", fault_va, faulted_env->prog_name, faulted_env->env_id);
		//print_trapframe(tf);

		table_fault_handler(faulted_env, fault_va);
	}
	else
	{
		if (userTrap)
		{
			/*============================================================================================*/
			//TODO: [PROJECT'26.GM#3] FAULT HANDLER I - [11] Check for invalid pointers
			//(e.g. pointing to unmarked user heap page, kernel or wrong access rights),
			//your code is here
			 
			uint32 hoor_fault_page = ROUNDDOWN(fault_va, PAGE_SIZE);
			// Calculates the starting address of the page containing the fault address.
			// By2arrab el fault address le awel el page 3ashan ageeb el page elly 7asal feha el fault.
 
			if (fault_va >= USER_TOP)
			{
				// Checks whether the fault address belongs to the kernel address space.
					// Byet2aked en el address mesh tab3 el kernel 3ashan el user process maye3rafsh yousal leeh.
				//cprintf("[PAGEFAULT] Env %d rejected: va %x is a kernel address (USER_TOP=%x) \n",
			//	       faulted_env->env_id, fault_va, USER_TOP);
				// Logs that the process attempted to access a kernel address.
					// Beysagel en el process 7awel tewsal le address tab3 el kernel.

					env_exit();
					// Terminates the current user environment.
					// Byenahy el user environment elly 7awel tewsal le address mamnoo3.

				return;
				// Stops executing the current function.
					// Bywa2af tanfeez el function hena.
			}


			int perms = pt_get_page_permissions(
			    faulted_env->env_page_directory,
				 hoor_fault_page
			);
			// Retrieves the permissions associated with the faulting page.
			// Begib el permissions beta3et el page elly 7asal feha el fault.


			if (fault_va >= USER_HEAP_START &&
			    fault_va < USER_HEAP_MAX)
				// Checks whether the fault address is inside the user heap range.
					// Beyet2aked en el fault address dakhel el range beta3 el user heap.
			{
			    if (perms == -1 )
			    	// Checks whether the page table is missing.
			    	    	// Byet2aked law el page table mesh mawgood.
			    {

			    	//cprintf("[PAGEFAULT] Env %d rejected: heap va %x has no page table  \n",
			    			    //   faulted_env->env_id, fault_va);
			    			// Logs that the heap address has no valid page table.
			    			// Beysagel en el heap address malhash page table sah.

			    			env_exit();
			    			// Terminates the current user environment.
			    			// Byenahy el user environment 3ashan el access mesh valid.

			    			return;
			    			// Stops executing the current function.
			    			// Bywa2af tanfeez el function hena.		    
			    
			    }


			    if (!(perms & PERM_UHPAGE))
			      	// Checks whether the heap page is not marked with the user heap permission.
			      	// Byet2aked en el heap page mesh ma3moolaha marking b PERM_UHPAGE.
			      {
			    	//cprintf("[PAGEFAULT] Env %d rejected: heap page %x is unmarked (perms=%x) \n",
			      		      // faulted_env->env_id, fault_page, perms);
			      	// Logs that the heap page is not marked as a user heap page.
			      	// Beysagel en el heap page mesh marked ka user heap page.

			      	env_exit();
			      	// Terminates the current user environment.
			      	// Byenahy el user environment 3ashan el page mesh valid.

			      	return;
			      	// Stops executing the current function.
			      	// Bywa2af tanfeez el function hena.
			      }
			  }

			  if ((tf->tf_err & 0x2) &&
			      (perms != -1) &&
			      (perms & PERM_PRESENT) &&
			      !(perms & PERM_WRITEABLE))
			  	// Checks whether the fault was caused by writing to a present read-only page.
			  	// Beyeshof law el fault sababoh write 3ala page mawgooda bas read-only.
			  {
				  //cprintf("[PAGEFAULT] Env %d rejected: write to read-only page %x (perms=%x, err=%x)  \n",
			  		    //   faulted_env->env_id, fault_page, perms, tf->tf_err);
			  	// Logs that the process attempted to write to a read-only page.
			  	// Beysagel en el process 7awel ye3mel write 3ala page mesh masmoo7 el ketaba feeha.

			  	env_exit();
			  	// Terminates the current user environment.
			  	// Byenahy el user environment 3ashan el write operation mamnoo3a.

			  	return;
			  	// Stops executing the current function.
			  	// Bywa2af tanfeez el function hena.
			  }
			/*============================================================================================*/
		}

		/*2022: Check if fault due to Access Rights */
		int perms = pt_get_page_permissions(faulted_env->env_page_directory, fault_va);
		if (perms & PERM_PRESENT)
			panic("Page @va=%x is exist! page fault due to violation of ACCESS RIGHTS\n", fault_va) ;
		/*============================================================================================*/

		// we have normal page fault =============================================================
		faulted_env->pageFaultsCounter ++ ;

//		cprintf("[%08s] user PAGE fault va %08x\n", faulted_env->prog_name, fault_va);
//		cprintf("\nPage working set BEFORE fault handler...\n");
//		env_page_ws_print(faulted_env);
		//int ffb = sys_calculate_free_frames();

		if(isBufferingEnabled())
		{
			__page_fault_handler_with_buffering(faulted_env, fault_va);
		}
		else
		{
			page_fault_handler(faulted_env, fault_va);
		}

		//2026: IF SUCCESSFULLY HANDLE THE FAULT, RESET THE REPETITION VALUE (Bug is handled el7 :))
		//To avoid considering 3 successive SUCCESSFUL faults on same page as an error
		{
			num_repeated_fault = 0;
			last_eip = 0;
			before_last_eip = 0;
			last_fault_va = 0;
			before_last_fault_va = 0;
		}
//		cprintf("\nPage working set AFTER fault handler...\n");
//		env_page_ws_print(faulted_env);
		//		int ffa = sys_calculate_free_frames();
		//		cprintf("fault handling @%x: difference in free frames (after - before = %d)\n", fault_va, ffa - ffb);
	}

	/*************************************************************/
	//Refresh the TLB cache
	tlbflush();
	/*************************************************************/
}


//=========================
// [2] TABLE FAULT HANDLER:
//=========================
void table_fault_handler(struct Env * curenv, uint32 fault_va)
{
	//cprintf("table_fault_handler @%x\n", fault_va);
	//panic("table_fault_handler() is not implemented yet...!!");
	//Check if it's a stack page
	uint32* ptr_table;
#if USE_KHEAP
	{
		ptr_table = create_page_table(curenv->env_page_directory, (uint32)fault_va);
	}
#else
	{
		__static_cpt(curenv->env_page_directory, (uint32)fault_va, &ptr_table);
	}
#endif
}

//=========================
// [3] PAGE FAULT HANDLER:
//=========================
/* Calculate the number of page faults according th the OPTIMAL replacement strategy
 * Given:
 * 	1. Initial Working Set List (that the process started with)
 * 	2. Max Working Set Size
 * 	3. Page References List (contains the stream of referenced VAs till the process finished)
 *
 * 	IMPORTANT: This function SHOULD NOT change any of the given lists
 */
int get_optimal_num_faults(struct WS_List *initWorkingSet, int maxWSSize, struct PageRef_List *pageReferences)
{
	panic("get_optimal_num_faults() is not implemented yet...!!");
}


void page_fault_handler(struct Env * faulted_env, uint32 fault_va)
{
#if USE_KHEAP
    struct WorkingSetElement *victimWSElement = NULL;
    uint32 activeWSSize = LIST_SIZE(&(faulted_env->page_WS_active_list));
    uint32 secondWSSize = LIST_SIZE(&(faulted_env->page_WS_second_list));
#else
    int iWS = faulted_env->page_last_WS_index;
    uint32 activeWSSize = env_page_ws_get_size(faulted_env);
#endif

    uint32 fault_page = ROUNDDOWN(fault_va, PAGE_SIZE);
    uint32 *dir = faulted_env->env_page_directory;

    uint32 activeLimit =
        faulted_env->page_WS_max_size - faulted_env->page_2nd_WS_size;

    if (activeWSSize + secondWSSize < faulted_env->page_WS_max_size)
    {
        if (isPageReplacmentAlgorithmFIFO())
        {
            //TODO: [PROJECT'26.GM#3] FAULT HANDLER I - [12] Placement
            //Your code is here
            //Comment the following line
            //panic("page_fault_handler().FIFO PLACEMENT is not implemented yet...!!");
           // cprintf("[PAGEFAULT] Env %d: FIFO placement for va %x (page %x), active=%d second=%d max=%d  \n",
              //    faulted_env->env_id, fault_va, fault_page,
               //    LIST_SIZE(&(faulted_env->page_WS_active_list)),
                //   LIST_SIZE(&(faulted_env->page_WS_second_list)),
                  // faulted_env->page_WS_max_size);
            // Logs the environment and page information when FIFO placement starts.
            // Byetba3 ma3lomat el environment wel page lama FIFO placement tebda2.

            struct FrameInfo *hoor_frame = NULL;
            int  hoor_ret = allocate_frame(&hoor_frame);

            if (hoor_ret  != 0 || hoor_frame == NULL)
            {
               // cprintf
//("[MEMORY] Frame allocation failed: ret=%d frame=%x  \n", ret, (uint32)frame);
                // Logs an error when frame allocation fails.
                // Byetba3 error law el frame allocation fashlet.

                panic("FIFO Placement: Cannot allocate frame!");
            }
          //  cprintf("[MEMORY] Frame %d allocated for page %x  \n", to_frame_number(frame), fault_page);
            // Logs the allocated frame number and the page address.
            // Byetba3 raqam el frame elly et7agaz wel address beta3 el page.

            hoor_ret= map_frame(
                dir,
				hoor_frame,
                fault_page,
                PERM_USER | PERM_WRITEABLE
            );

            if (hoor_ret != 0)
            {
              //  UE_LOG("[MEMORY] Mapping page %x failed: ret=%d, freeing frame %d  \n",
                      // fault_page, ret, to_frame_number(frame));
                // Logs the mapping failure and indicates that the frame will be freed.
                // Byetba3 en el mapping fashlet w en el frame hayet3emelo free.

                free_frame(hoor_frame);
                panic("FIFO Placement: Cannot map frame!");
            }
           // cprintf("[MEMORY] Page %x mapped to frame %d, perms=%x  \n", fault_page,
              //     to_frame_number(frame), pt_get_page_permissions(dir, fault_page));
            // Logs the mapped page, its frame number, and its permissions.
            // Byetba3 el page elly et3amellha mapping, raqam el frame, wel permissions beta3etha.

            hoor_ret = pf_read_env_page(faulted_env, (void*)fault_page);

            if (hoor_ret == E_PAGE_NOT_EXIST_IN_PF)
            {
                if ((fault_page >= USER_HEAP_START && fault_page < USER_HEAP_MAX) ||
                    (fault_page >= USTACKBOTTOM && fault_page < USTACKTOP))
                {
                   // cprintf("[PAGEFILE] Page %x not in page file: valid heap/stack page, zero-filling \n", fault_page);
                    // Logs that the page is missing from the page file but belongs to a valid heap or stack range.
                    // Byetba3 en el page mesh mawgooda fel page file bas betetba3 le heap aw stack valid.

                    memset((void*)fault_page, 0, PAGE_SIZE);
                }
                else
                {
                  // cprintf("[PAGEFAULT] Page %x not in page file and outside heap/stack: killing env %d  \n",
                        //   fault_page, faulted_env->env_id);
                    // Logs that the missing page is outside valid heap and stack ranges, so the environment will be terminated.
                    // Byetba3 en el page mesh fel page file w barra el heap wel stack, fa el environment hayet2afel.

                    unmap_frame(dir, fault_page);
                    env_exit();
                    return;
                }
            }
            else if (hoor_ret != 0)
            {
               // cprintf("[PAGEFILE] Read of page %x failed with code %d  \n", fault_page, ret);
                // Logs the page-file read failure and its returned error code.
                // Byetba3 en 2arayet el page mn el page file fashlet w byetba3 error code.

                unmap_frame(dir, fault_page);
                panic("FIFO Placement: Cannot read page from page file!");
            }
           // else
           // {
               // cprintf("[PAGEFILE] Page %x loaded from page file  \n", fault_page);
                // Confirms that the page was successfully loaded from the page file.
                // By2akked en el page et7amalet بنجاح mn el page file.
           // }


            pt_set_page_permissions(
                dir,
                fault_page,
                0,
                PERM_USED | PERM_MODIFIED
            );

            struct WorkingSetElement *wsElement =
                env_page_ws_list_create_element(faulted_env, fault_page);

            if (wsElement == NULL)
            {
                //cprintf("[WORKINGSET] Creating element for page %x failed   \n", fault_page);
                // Logs a failure when creating a working set element.
                // Byetba3 error law insha2 working set element lel page fashal.

                panic("FIFO Placement: Cannot create WS element!");
            }

            LIST_INSERT_TAIL(&(faulted_env->page_WS_active_list), wsElement);
          // cprintf("[WORKINGSET] Page %x added at the tail of the active list, size=%d/%d  \n",
              //     fault_page, LIST_SIZE(&(faulted_env->page_WS_active_list)), faulted_env->page_WS_max_size);
            // Logs that the page was inserted at the end of the active list and displays its size.
            // Byetba3 en el page et7atet fe a5er el active list w byewada7 7agm el list.

            if (LIST_SIZE(&(faulted_env->page_WS_active_list)) == faulted_env->page_WS_max_size)
            {
                faulted_env->page_last_WS_element = LIST_FIRST(&(faulted_env->page_WS_active_list));
               // cprintf("[WORKINGSET] Working set is full: next FIFO victim is page %x  \n",
                 //      faulted_env->page_last_WS_element->virtual_address);
                // Logs the page that will be selected as the next FIFO victim.
                // Byetba3 el page elly hatet5tar ka next victim fe FIFO.
            }
            else
            {
                faulted_env->page_last_WS_element = NULL;
               // cprintf("[WORKINGSET] Working set not full yet: replacement pointer is NULL  \n");
                // Logs that the working set is not full and the replacement pointer is NULL.
                // Byetba3 en el working set lesa melemtesh w en el replacement pointer b NULL.
            }
        }

        else if (isPageReplacmentAlgorithmLRU(PG_REP_LRU_LISTS_APPROX))
        {
            //TODO: [PROJECT'26.IM#1] FAULT HANDLER II - [2] LRU Placement
            //Your code is here
            //Comment the following line
            //panic("page_fault_handler().LRU PLACEMENT is not implemented yet...!!");
          //  cprintf("[PAGEFAULT] Env %d: LRU placement for va %x (page %x), active=%d second=%d activeLimit=%d max=%d  \n",
                 //  faulted_env->env_id, fault_va, fault_page,
                 //  LIST_SIZE(&(faulted_env->page_WS_active_list)),
                  // LIST_SIZE(&(faulted_env->page_WS_second_list)),
                  // activeLimit, faulted_env->page_WS_max_size);
            // Logs the environment, faulting page, and working set sizes when LRU placement starts.
            // Byetba ma3lomat el environment wel page elly 3amlet fault w 7agm el working sets lama LRU placement tebda2.

            struct WorkingSetElement *hoor_hit = NULL;
            struct WorkingSetElement *hoor_scan = NULL;

            LIST_FOREACH(
                hoor_scan,
                &(faulted_env->page_WS_second_list),
                WorkingSetElement
            )
            {
                if (hoor_scan->virtual_address == fault_page)
                {
                	hoor_hit = hoor_scan;
                    break;
                }
            }

            if (hoor_hit != NULL)
            {
                //cprintf("[WORKINGSET] Page %x found in the second list: promoting it, no frame or page-file access  \n", fault_page);
                // Logs that the faulting page was found in the second list and will be promoted.
                // Byetba en el page elly 3amlet fault etla2et fel second list w hate3melha promotion.

                LIST_REMOVE(&(faulted_env->page_WS_second_list), hoor_hit);
                pt_set_page_permissions(dir, fault_page, PERM_PRESENT, 0);

                int hoor_p = pt_get_page_permissions(dir, fault_page);
                if (hoor_p != -1 && (hoor_p & PERM_PRESENT)){
                    //cprintf("[WORKINGSET] Page %x is PRESENT again (perms=%x)  \n", fault_page, p);
                    // Confirms that the promoted page is present again and displays its permissions.
                    // By2akked en el page ba2et PRESENT tany w byetba3 el permissions beta3etha.
                }
                else{
                   // cprintf("[WORKINGSET] ERROR: page %x is still not present after promotion (perms=%x)  \n", fault_page, p);
                    // Logs an error if the page is still not present after promotion.
                    // Byetba3 error law el page lesa mesh PRESENT ba3d el promotion.
                }
            }
            else
            {
               // cprintf("[WORKINGSET] Page %x is not in the second list: loading it as a new page  \n", fault_page);
                // Logs that the page was not found in the second list and must be loaded as a new page.
                // Byetba3 en el page mesh mawgooda fel second list w lazem tet7amel ka page gedida.

                struct FrameInfo *hoor_frame = NULL;
                int hoor_ret = allocate_frame(&hoor_frame);

                if (hoor_ret != 0 || hoor_frame == NULL)
                {
                    //cprintf("[MEMORY] Frame allocation failed: ret=%d frame=%x  \n", ret, (uint32)frame);
                    // Logs an error when frame allocation fails.
                    // Byetba3 error law el frame allocation fashlet.

                    panic("LRU Placement: Cannot allocate frame!");
                }
               // cprintf("[MEMORY] Frame %d allocated for page %x  \n", to_frame_number(frame), fault_page);
                // Logs the allocated frame number and the page address.
                // Byetba3 raqam el frame elly et7agaz wel address beta3 el page.

                hoor_ret = map_frame(dir, hoor_frame, fault_page, PERM_USER | PERM_WRITEABLE);

                if (hoor_ret != 0)
                {
                   // cprintf("[MEMORY] Mapping page %x failed: ret=%d, freeing frame %d  \n",
                     //      fault_page, ret, to_frame_number(frame));
                    // Logs the mapping failure and indicates that the frame will be freed.
                    // Byetba3 en el mapping fashlet w en el frame hayet3emelo free.

                    free_frame(hoor_frame );
                    panic("LRU Placement: Cannot map frame!");
                }
               // cprintf("[MEMORY] Page %x mapped to frame %d  \n", fault_page, to_frame_number(frame));
                // Logs the mapped page and its frame number.
                // Byetba3 el page elly et3amellha mapping w raqam el frame beta3ha.

                hoor_ret = pf_read_env_page(faulted_env, (void*)fault_page);

                if (hoor_ret == E_PAGE_NOT_EXIST_IN_PF)
                {
                    if ((fault_page >= USER_HEAP_START && fault_page < USER_HEAP_MAX) ||
                        (fault_page >= USTACKBOTTOM && fault_page < USTACKTOP))
                    {
                       // cprintf("[PAGEFILE] Page %x not in page file: valid heap/stack page, zero-filling \n", fault_page);
                        // Logs that the page is missing from the page file but belongs to a valid heap or stack range.
                        // Byetba3 en el page mesh mawgooda fel page file bas betetba3 le heap aw stack valid.

                        memset((void*)fault_page, 0, PAGE_SIZE);
                    }
                    else
                    {
                       // cprintf("[PAGEFAULT] Page %x not in page file and outside heap/stack: killing env %d  \n",
                            //   fault_page, faulted_env->env_id);
                        // Logs that the missing page is outside valid heap and stack ranges, so the environment will be terminated.
                        // Byetba3 en el page mesh fel page file w barra el heap wel stack, fa el environment hayet2afel.

                        unmap_frame(dir, fault_page);
                        env_exit();
                        return;
                    }
                }
                else if (hoor_ret != 0)
                {
                   // cprintf("[PAGEFILE] Read of page %x failed with code %d  \n", fault_page, ret);
                    // Logs the page-file read failure and its returned error code.
                    // Byetba3 en 2arayet el page mn el page file fashlet w byetba3 error code.

                    unmap_frame(dir, fault_page);
                    panic("LRU Placement: Cannot read page from page file!");
                }
                else
                {
                    //cprintf("[PAGEFILE] Page %x loaded from page file \n", fault_page);
                    // Confirms that the page was successfully loaded from the page file.
                    // By2akked en el page et7amalet !/ mn el page file.
                }

                pt_set_page_permissions(dir, fault_page, 0, PERM_USED | PERM_MODIFIED);

                hoor_hit = env_page_ws_list_create_element(faulted_env, fault_page);

                if (hoor_hit == NULL)
                {
                   // cprintf("[WORKINGSET] Creating element for page %x failed  \n", fault_page);
                    // Logs a failure when creating a working set element.
                    // Byetba3 error law insha2 working set element lel page fashal.

                    panic("LRU Placement: Cannot create WS element!");
                }
            }

            if (LIST_SIZE(&(faulted_env->page_WS_active_list)) >= activeLimit)
            {
                struct WorkingSetElement *hoor_oldest = LIST_LAST(&(faulted_env->page_WS_active_list));

                if (hoor_oldest != NULL)
                {
                    //cprintf("[WORKINGSET] Active list is full (%d/%d): demoting oldest page %x to the second list  \n",
                      ////     LIST_SIZE(&(faulted_env->page_WS_active_list)), activeLimit, oldest->virtual_address);
                    // Logs that the active list reached its limit and identifies the page being demoted.
                    // Byetba en el active list weslet lel limit w by7aded el page elly hateenzel lel second list.

                    LIST_REMOVE(&(faulted_env->page_WS_active_list), hoor_oldest);
                    pt_set_page_permissions(dir, hoor_oldest->virtual_address, 0, PERM_PRESENT);
                    LIST_INSERT_HEAD(&(faulted_env->page_WS_second_list), hoor_oldest);

                   // cprintf("[WORKINGSET] Page %x is now at the head of the second list (second=%d)  \n",
                        //   oldest->virtual_address, LIST_SIZE(&(faulted_env->page_WS_second_list)));
                    // Logs that the demoted page was inserted at the head of the second list.
                    // Byetba3 en el page elly etna2alet et7atet fe awel el second list.
                }
                else
                {
                   // cprintf("[WORKINGSET] Active list is at its limit (%d) but empty: nothing to demote  \n", activeLimit);
                    // Logs that the active list reached its limit but contains no page to demote.
                    // Byetba3 en el active list weslet lel limit bas fadya w mafesh page tetna2el.
                }
            }
            else
            {
            	//cprintf("[WORKINGSET] Active list has room (%d/%d): no demotion \n",
                 //      LIST_SIZE(&(faulted_env->page_WS_active_list)), activeLimit);
                // Logs that the active list still has available space and no demotion is needed.
                // Byetba3 en lesa fe makan fel active list w mesh me7tagen nena2el ay page.
            }

            LIST_INSERT_HEAD(&(faulted_env->page_WS_active_list), hoor_hit);

          // cprintf("[WORKINGSET] Page %x inserted at the head of the active list: active=%d second=%d total=%d max=%d  \n",
                //   fault_page,
                  // LIST_SIZE(&(faulted_env->page_WS_active_list)),
                 //  LIST_SIZE(&(faulted_env->page_WS_second_list)),
                  // LIST_SIZE(&(faulted_env->page_WS_active_list)) + LIST_SIZE(&(faulted_env->page_WS_second_list)),
                  // faulted_env->page_WS_max_size);
            // Logs the insertion of the page at the head of the active list and displays both list sizes.
            // Byetba3 en el page et7atet fe awel el active list w byewada7 7agm el list el active wel second.
        }
    }

    else
    {
        if (isPageReplacmentAlgorithmFIFO())
        {
            //TODO: [PROJECT'26.IM#1] FAULT HANDLER II - [1] FIFO Replacement
            //Your code is here
            //Comment the following line
            //panic("page_fault_handler().FIFO REPLACEMENT is not implemented yet...!!");
           // cprintf("[PAGEREPLACE] Env %d: FIFO replacement for va %x (page %x), active=%d max=%d  \n",
              //     faulted_env->env_id, fault_va, fault_page,
               // LIST_SIZE(&(faulted_env->page_WS_active_list)), faulted_env->page_WS_max_size);
            // Logs the environment and working set information when FIFO replacement starts.
            // Byetba ma3lomat el environment wel working set lama FIFO replacement tebda2.

            victimWSElement = faulted_env->page_last_WS_element;

            if (victimWSElement == NULL)
            {
               // cprintf("[PAGEREPLACE] Replacement pointer is NULL: using the head of the active list \n");
                // Logs that the replacement pointer is NULL and the head will be used instead.
                // Byetba3 en el replacement pointer b NULL w hayesta5dem awel element fel active list.

                victimWSElement = LIST_FIRST(&(faulted_env->page_WS_active_list));
            }

            if (victimWSElement == NULL)
            {
                //cprintf("[PAGEREPLACE] Active list is empty: there is no victim to select  \n");
                // Logs that the active list is empty and no victim can be selected.
                // Byetba3 en el active list fadya w mesh hayenfa3 ne5tar minha victim.

                panic("FIFO Replacement: Working Set is empty!");
            }

            uint32 hoor_victimVA = victimWSElement->virtual_address;
            //cprintf("[PAGEREPLACE] Victim page selected: %x  \n", victimVA);
            // Logs the virtual address of the selected FIFO victim page.
            // Byetba3 el virtual address beta3 el page elly et5etaret ka FIFO victim.

            uint32 *hoor_ptr_page_table = NULL;

            struct FrameInfo *hoor_victimFrame = get_frame_info(dir, hoor_victimVA, &hoor_ptr_page_table);

            int hoor_permissions = pt_get_page_permissions(dir, hoor_victimVA);

            if (hoor_victimFrame != NULL && (hoor_permissions & PERM_MODIFIED))
            {
            	//cprintf("[PAGEREPLACE] Victim %x is modified (perms=%x): writing it to the page file  \n",
                   //    victimVA, permissions);
                // Logs that the selected victim is modified and must be written to the page file.
                // Byetba3 en el victim et3addel w lazem yetekteb fel page file.

                pf_update_env_page(faulted_env, hoor_victimVA, hoor_victimFrame);
                //cprintfUE_LOG("[PAGEFILE] Victim %x written to the page file  \n", victimVA);
                // Confirms that the modified victim page was written to the page file.
                // By2akked en el victim page eteketeb fel page file.
            }
            else if (hoor_victimFrame == NULL)
            {
            	//cprintf("[PAGEREPLACE] Victim %x has no frame (perms=%x): nothing to write back  \n",
                      // victimVA, permissions);
                // Logs that the victim has no frame, so no write-back is required.
                // Byetba3 en el victim mafesh frame, fa mesh me7tag yetekteb fel page file.
            }
            else
            {
            	//cprintf("[PAGEREPLACE] Victim %x is clean (perms=%x): no page-file write needed  \n",
                     //  victimVA, permissions);
                // Logs that the victim page is clean and does not need to be written to the page file.
                // Byetba3 en el victim page clean w mesh me7taga tetekteb fel page file.
            }

            unmap_frame(dir, hoor_victimVA);
            //cprintf("[MEMORY] Victim %x unmapped and its frame released  \n", victimVA);
            // Confirms that the victim page was unmapped and its frame was released.
            // By2akked en el victim page et3amellha unmap wel frame beta3ha et3emelo free.

            struct FrameInfo *hoor_frame = NULL;

            int hoor_ret = allocate_frame(&hoor_frame);

            if (hoor_ret != 0 || hoor_frame == NULL)
            {
            	//cprintf("[MEMORY] Frame allocation failed: ret=%d frame=%x  \n", ret, (uint32)frame);
                // Logs an error when frame allocation fails.
                // Byetba3 error law el frame allocation fashlet.

                panic("FIFO Replacement: Cannot allocate frame!");
            }
            //cprint("[MEMORY] Frame %d allocated for page %x  \n", to_frame_number(frame), fault_page);
            // Logs the allocated frame number and the faulting page address.
            // Byetba3 raqam el frame elly et7agaz wel address beta3 el page elly 3amlet fault.

            hoor_ret = map_frame(dir, hoor_frame, fault_page, PERM_USER | PERM_WRITEABLE);

            if (hoor_ret != 0)
            {
            	//cprintf("[MEMORY] Mapping page %x failed: ret=%d, freeing frame %d  \n",
                     //  fault_page, ret, to_frame_number(frame));
                // Logs the mapping failure and indicates that the allocated frame will be freed.
                // Byetba3 en el mapping fashlet w en el frame elly et7agaz hayet3emelo free.

                free_frame(hoor_frame);
                panic("FIFO Replacement: Cannot map frame!");
            }
            //cprintf("[MEMORY] Page %x mapped to frame %d  \n", fault_page, to_frame_number(frame));
            // Logs the mapped page and its frame number.
            // Byetba3 el page elly et3amellha mapping w raqam el frame beta3ha.

            hoor_ret = pf_read_env_page(faulted_env, (void*)fault_page);

            if (hoor_ret == E_PAGE_NOT_EXIST_IN_PF)
            {
                if ((fault_page >= USER_HEAP_START && fault_page < USER_HEAP_MAX) ||
                    (fault_page >= USTACKBOTTOM && fault_page < USTACKTOP))
                {
                	//cprintf("[PAGEFILE] Page %x not in page file: valid heap/stack page, zero-filling  \n", fault_page);
                    // Logs that the page is missing from the page file but belongs to a valid heap or stack range.
                    // Byetba3 en el page mesh mawgooda fel page file bas betetba3 le heap aw stack valid.

                    memset((void*)fault_page, 0, PAGE_SIZE);
                }
                else
                {
                	//cprintf("[PAGEFAULT] Page %x not in page file and outside heap/stack: killing env %d "
                          // "(victim %x was already evicted)  \n", fault_page, faulted_env->env_id, victimVA);
                    // Logs that the missing page is outside valid heap and stack ranges after the victim was evicted.
                    // Byetba3 en el page mesh fel page file w barra el heap wel stack ba3d ma el victim etshaal.

                    unmap_frame(dir, fault_page);
                    env_exit();
                    return;
                }
            }
            else if (hoor_ret != 0)
            {
            	//cprintf("[PAGEFILE] Read of page %x failed with code %d  \n", fault_page, ret);
                // Logs the page-file read failure and its returned error code.
                // Byetba3 en 2arayet el page mn el page file fashlet w byetba3 error code.

                unmap_frame(dir, fault_page);
                panic("FIFO Replacement: Cannot read page from page file!");
            }
            else
            {
            	//cprintf("[PAGEFILE] Page %x loaded from the page file  \n", fault_page);
                // Confirms that the page was successfully loaded from the page file.
                // By2akked en el page et7amalet benaga7 mn el page file.
            }

            pt_set_page_permissions(dir, fault_page, 0, PERM_USED | PERM_MODIFIED);

            victimWSElement->virtual_address = fault_page;
            victimWSElement->time_stamp = 0;
            victimWSElement->sweeps_counter = 0;
            //cprintf("[WORKINGSET] Element of victim %x now holds page %x (list position unchanged)  \n",
                //   victimVA, fault_page);
            // //Logs that the victim's working set element now represents the new page without changing its list position.
            // Byetba3 en el working set element beta3 el victim ba2a byeshawar 3ala el page el gedida men 8er ma y8ayar makanoh fel list.

            faulted_env->page_last_WS_element = LIST_NEXT(victimWSElement);

            if (faulted_env->page_last_WS_element == NULL)
            {
                faulted_env->page_last_WS_element = LIST_FIRST(&(faulted_env->page_WS_active_list));
                //cprintf("[WORKINGSET] Pointer wrapped around to the head of the active list  \n");
                // Logs that the FIFO replacement pointer returned to the head of the active list.
                // Byetba3 en el FIFO pointer rag3 tany le awel el active list.
            }

            //cprintf("[PAGEREPLACE] Replacement done: %x replaced by %x, next victim=%x, active=%d  \n",
                   //victimVA, fault_page,
                   //faulted_env->page_last_WS_element ? faulted_env->page_last_WS_element->virtual_address : 0,
                  // LIST_SIZE(&(faulted_env->page_WS_active_list)));
            // Logs the completed replacement, the old and new pages, and the next victim.
            // Byetba3 en el replacement khales w byewada7 el page el adima wel gedida wel victim el gay.
        }
        else if (isPageReplacmentAlgorithmLRU(PG_REP_LRU_LISTS_APPROX))
        {
            //TODO: [PROJECT'26.IM#1] FAULT HANDLER II - [3] LRU Replacement
            //Your code is here
            //Comment the following line
            //panic("page_fault_handler().LRU REPLACEMENT is not implemented yet...!!");
        	//cprintf("[PAGEREPLACE] Env %d: LRU replacement for va %x (page %x), active=%d second=%d activeLimit=%d max=%d  \n",
                  // faulted_env->env_id, fault_va, fault_page,
                   //LIST_SIZE(&(faulted_env->page_WS_active_list)),
                   //LIST_SIZE(&(faulted_env->page_WS_second_list)),
                  // activeLimit, faulted_env->page_WS_max_size);
            // Logs the environment, faulting page, and working set sizes when LRU replacement starts.
            // Byetba ma3lomat el environment wel page elly 3amlet fault w 7agm el working sets lama LRU replacement tebda2.

            /* Case A: faulted page is already in the second list -> no eviction */

            struct WorkingSetElement *hoor_hit = NULL;
            struct WorkingSetElement *hoor_scan = NULL;

            LIST_FOREACH(hoor_scan, &(faulted_env->page_WS_second_list), WorkingSetElement)
            {
                if (hoor_scan->virtual_address == fault_page)
                {
                	hoor_hit = hoor_scan;
                    break;
                }
            }

            if (hoor_hit != NULL)
            {
            	//cprintf("[WORKINGSET] Page %x found in the second list: promoting it, nothing is evicted  \n", fault_page);
                // Logs that the faulting page was found in the second list and will be promoted without eviction.
                // Byetba en el page elly 3amlet fault etla2et fel second list w hate3melha promotion men 8er eviction.

                LIST_REMOVE(&(faulted_env->page_WS_second_list), hoor_hit);
                pt_set_page_permissions(dir, fault_page, PERM_PRESENT, 0);

                int p = pt_get_page_permissions(dir, fault_page);
                if (p != -1 && (p & PERM_PRESENT)){
                	//cprintf("[WORKINGSET] Page %x is PRESENT again (perms=%x)  \n", fault_page, p);
                    // Confirms that the promoted page is present again and displays its permissions.
                    // By2akked en el page ba2et PRESENT tany w byetba3 el permissions beta3etha.
                	}
                else{
                	//cprint("[WORKINGSET] ERROR: page %x is still not present after promotion (perms=%x)  \n", fault_page, p);
                    // Logs an error if the page is still not present after promotion.
                    // Byetba3 error law el page lesa mesh PRESENT ba3d el promotion.
                    }

                if (LIST_SIZE(&(faulted_env->page_WS_active_list)) >= activeLimit)
                {
                    struct WorkingSetElement *hoor_oldest = LIST_LAST(&(faulted_env->page_WS_active_list));

                    if (hoor_oldest != NULL)
                    {
                    	//cprintf("[WORKINGSET] Active list is full (%d/%d): demoting oldest page %x to the second list \n",
                              // LIST_SIZE(&(faulted_env->page_WS_active_list)), activeLimit, oldest->virtual_address);
                        // Logs that the active list reached its limit and identifies the page being demoted.
                        // Byetba3 en el active list weslet lel limit w by7aded el page elly hateenzel lel second list.

                        LIST_REMOVE(&(faulted_env->page_WS_active_list), hoor_oldest);
                        pt_set_page_permissions(dir, hoor_oldest->virtual_address, 0, PERM_PRESENT);
                        LIST_INSERT_HEAD(&(faulted_env->page_WS_second_list), hoor_oldest);
                    }
                    else
                    {
                    	//cprintf("[WORKINGSET] Active list is at its limit (%d) but empty: nothing to demote  \n", activeLimit);
                        // Logs that the active list reached its limit but contains no page to demote.
                        // Byetba3 en el active list weslet lel limit bas fadya w mafesh page tetna2el.
                    }
                }
                else
                {
                	//cprintf("[WORKINGSET] Active list has room (%d/%d): no demotion  \n",
                          // LIST_SIZE(&(faulted_env->page_WS_active_list)), activeLimit);
                    // Logs that the active list still has available space and no demotion is needed.
                    // Byetba3 en lesa fe makan fel active list w mesh me7tagen nena2el ay page.
                }

                LIST_INSERT_HEAD(&(faulted_env->page_WS_active_list), hoor_hit);

                //cprintf("[WORKINGSET] Page %x inserted at the head of the active list: active=%d second=%d total=%d max=%d  \n",
                    //   fault_page,
                       //LIST_SIZE(&(faulted_env->page_WS_active_list)),
                      // LIST_SIZE(&(faulted_env->page_WS_second_list)),
                       //LIST_SIZE(&(faulted_env->page_WS_active_list)) + LIST_SIZE(&(faulted_env->page_WS_second_list)),
                       //faulted_env->page_WS_max_size);
                // Logs the promoted page insertion and displays the active, second, and total working set sizes.
                // Byetba3 en el page elly et3amellha promotion et7atet fe awel el active list w byewada7 7agm el lists.
            }
            else
            {
                /* Case B: new page -> evict the LRU page of the second list (its tail) */

            	//cprintf("[PAGEREPLACE] Page %x is not in the second list: evicting the LRU page  \n", fault_page);
                // Logs that the faulting page is not in the second list, so an LRU victim must be evicted.
                // Byetba3 en el page mesh fel second list, fa lazem yetshaal LRU victim.

                victimWSElement = LIST_LAST(&(faulted_env->page_WS_second_list));

                if (victimWSElement == NULL)
                {
                	//cprintf("[PAGEREPLACE] Second list is empty: no LRU victim (is page_2nd_WS_size = %d too small?) \n",
                         //  faulted_env->page_2nd_WS_size);
                    // Logs that the second list is empty and no LRU victim can be selected.
                    // Byetba3 en el second list fadya w mesh hayenfa3 ne5tar minha LRU victim.

                    panic("LRU Replacement: Second List is empty!");
                }

                uint32 hoor_victimVA = victimWSElement->virtual_address;
                //cprintf("[PAGEREPLACE] LRU victim selected (tail of second list): %x  \n", victimVA);
                // Logs the virtual address of the LRU victim selected from the tail of the second list.
                // Byetba3 el virtual address beta3 el LRU victim elly et5etar mn a5er el second list.

                int hoor_victimPerms = pt_get_page_permissions(dir, hoor_victimVA);

                if (hoor_victimPerms != -1 && (hoor_victimPerms & PERM_MODIFIED))
                {
                	//cprintf("[PAGEREPLACE] Victim %x is modified (perms=%x): writing it to the page file  \n", victimVA, victimPerms);
                    // Logs that the selected victim is modified and must be written to the page file.
                    // Byetba3 en el victim et3addel w lazem yetekteb fel page file.

                    uint32 *hoor_ptr_table = NULL;
                    struct FrameInfo *hoor_victimFrame = get_frame_info(dir, hoor_victimVA, &hoor_ptr_table);

                    if (hoor_victimFrame == NULL)
                    {
                    	//cprintf("[MEMORY] Victim %x is modified but has no frame  \n", victimVA);
                        // Logs an error when the modified victim has no frame.
          
                        // Byetba3 error law el victim et3addel bas mafesh frame beta3oh.

                        panic("LRU Replacement: Victim frame is NULL!");
                    }

                    pf_update_env_page(faulted_env, hoor_victimVA, hoor_victimFrame);
                    //cprintf("[PAGEFILE] Victim %x written to the page file (frame %d)  \n", victimVA, to_frame_number(victimFrame));
                    // Confirms that the modified victim was written to the page file and displays its frame number.
                    // By2akked en el victim elly et3addel etekteb fel page file w byetba3 raqam el frame.
                }
                else if (hoor_victimPerms == -1)
                {
                	//cprintf("[PAGEREPLACE] Victim %x has no page table (perms=-1): nothing to write back  \n", victimVA);
                    // Logs that the victim has no page table, so no write-back is performed.
                    // Byetba3 en el victim mafesh page table beta3to, fa mesh hayet3emelo write back.
                }
                else
                {
                	//cprintf("[PAGEREPLACE] Victim %x is clean (perms=%x): no page-file write needed \n", victimVA, victimPerms);
                    // Logs that the victim is clean and does not need to be written to the page file.
                    // Byetba3 en el victim clean w mesh me7tag yetekteb fel page file.
                }

                unmap_frame(dir, hoor_victimVA);
                LIST_REMOVE(&(faulted_env->page_WS_second_list), victimWSElement);
                //cprintf("[MEMORY] Victim %x unmapped, frame released, element unlinked (second=%d)  \n",
                     //  victimVA, LIST_SIZE(&(faulted_env->page_WS_second_list)));
                // Logs that the victim was unmapped, its frame released, and its element removed from the second list.
                // Byetba3 en el victim et3amello unmap wel frame etfada wel element etshal mn el second list.

                /* Load the faulted page */

                struct FrameInfo *hoor_frame = NULL;
                int hoor_ret = allocate_frame(&hoor_frame);

                if (hoor_ret != 0 || hoor_frame == NULL)
                {
                	//cprintf("[MEMORY] Frame allocation failed: ret=%d frame=%x  \n", ret, (uint32)frame);
                    // Logs an error when frame allocation fails.
                    // Byetba3 error law el frame allocation fashlet.

                    panic("LRU Replacement: Cannot allocate frame!");
                }
                //cprintf("[MEMORY] Frame %d allocated for page %x  \n", to_frame_number(frame), fault_page);
                // Logs the allocated frame number and the faulting page address.
                // Byetba3 raqam el frame elly et7agaz wel address beta3 el page elly 3amlet fault.

                hoor_ret = map_frame(dir, hoor_frame, fault_page, PERM_USER | PERM_WRITEABLE);

                if (hoor_ret != 0)
                {
                	//cprintf ("[MEMORY] Mapping page %x failed: ret=%d, freeing frame %d  \n",
                           //fault_page, ret, to_frame_number(frame));
                    // Logs the mapping failure and indicates that the allocated frame will be freed.
                    // Byetba3 en el mapping fashlet w en el frame elly et7agaz hayet3emelo free.

                    free_frame(hoor_frame);
                    panic("LRU Replacement: Cannot map frame!");
                }
                //cprintf("[MEMORY] Page %x mapped to frame %d  \n", fault_page, to_frame_number(frame));
                // Logs the mapped page and its frame number.
                // Byetba3 el page elly et3amellha mapping w raqam el frame beta3ha.

                hoor_ret = pf_read_env_page(faulted_env, (void*)fault_page);

                if (hoor_ret == E_PAGE_NOT_EXIST_IN_PF)
                {
                    if ((fault_page >= USER_HEAP_START && fault_page < USER_HEAP_MAX) ||
                        (fault_page >= USTACKBOTTOM && fault_page < USTACKTOP))
                    {
                    	//cprintf("[PAGEFILE] Page %x not in page file: valid heap/stack page, zero-filling  \n", fault_page);
                        // Logs that the page is missing from the page file but belongs to a valid heap or stack range.
                        // Byetba3 en el page mesh mawgooda fel page file bas betetba3 le heap aw stack valid.

                        memset((void*)fault_page, 0, PAGE_SIZE);
                    }
                    else
                    {
                       // //cprintf("[PAGEFAULT] Page %x not in page file and outside heap/stack: killing env %d "
                              // "(victim %x already evicted, its element is freed)   \n",
                              // fault_page, faulted_env->env_id, victimVA);
                        // Logs that the missing page is invalid and the environment will be terminated after eviction.
                        // Byetba3 en el page mesh fel page file w barra el heap wel stack, fa el environment hayet2afel ba3d el eviction.

                        unmap_frame(dir, fault_page);
                        kfree(victimWSElement);
                        env_exit();
                        return;
                    }
                }
                else if (hoor_ret != 0)
                {
                	//cprintf("[PAGEFILE] Read of page %x failed with code %d  \n", fault_page, ret);
                    // Logs the page-file read failure and its returned error code.
                    // Byetba3 en 2arayet el page mn el page file fashlet w byetba3 error code.

                    unmap_frame(dir, fault_page);
                    panic("LRU Replacement: Cannot read page from page file!");
                }
                else
                {
                	//cprintf("[PAGEFILE] Page %x loaded from the page file  \n", fault_page);
                    // Confirms that the page was successfully loaded from the page file.
                    // By2akked en el page et7amalet benaga7 mn el page file.
                }

                pt_set_page_permissions(dir, fault_page, 0, PERM_USED | PERM_MODIFIED);

                /* Demote the oldest active page to the head of the second list */

                if (LIST_SIZE(&(faulted_env->page_WS_active_list)) >= activeLimit)
                {
                    struct WorkingSetElement *hoor_oldest = LIST_LAST(&(faulted_env->page_WS_active_list));

                    if (hoor_oldest != NULL)
                    {
                    	//cprintf("[WORKINGSET] Active list is full (%d/%d): demoting oldest page %x to the second list  \n",
                              // LIST_SIZE(&(faulted_env->page_WS_active_list)), activeLimit, oldest->virtual_address);
                        // Logs that the active list reached its limit and identifies the oldest page being demoted.
                        // Byetba3 en el active list weslet lel limit w by7aded a2dam page hateenzel lel second list.

                        LIST_REMOVE(&(faulted_env->page_WS_active_list), hoor_oldest);
                        pt_set_page_permissions(dir, hoor_oldest->virtual_address, 0, PERM_PRESENT);
                        LIST_INSERT_HEAD(&(faulted_env->page_WS_second_list), hoor_oldest);
                    }
                    else
                    {
                    	//cprintf("[WORKINGSET] Active list is at its limit (%d) but empty: nothing to demote  \n", activeLimit);
                        // Logs that the active list reached its limit but contains no page to demote.
                        // Byetba3 en el active list weslet lel limit bas fadya w mafesh page tetna2el.
                    }
                }
                else
                {
                	//cprintf("[WORKINGSET] Active list has room (%d/%d): no demotion  \n",
                          // LIST_SIZE(&(faulted_env->page_WS_active_list)), activeLimit);
                    // Logs that the active list still has available space and no demotion is needed.
                    // Byetba3 en lesa fe makan fel active list w mesh me7tagen nena2el ay page.
                }

                /* Reuse the victim's element for the new page, at the active head */

                victimWSElement->virtual_address = fault_page;
                victimWSElement->time_stamp = 0;
                victimWSElement->sweeps_counter = 0;

                LIST_INSERT_HEAD(&(faulted_env->page_WS_active_list), victimWSElement);

                //cprintf("[PAGEREPLACE] Replacement done: %x replaced by %x: active=%d second=%d total=%d max=%d  \n",
                      // victimVA, fault_page,
                      // LIST_SIZE(&(faulted_env->page_WS_active_list)),
                      // LIST_SIZE(&(faulted_env->page_WS_second_list)),
                      // LIST_SIZE(&(faulted_env->page_WS_active_list)) + LIST_SIZE(&(faulted_env->page_WS_second_list)),
                      // faulted_env->page_WS_max_size);
                // Logs the completed LRU replacement and displays the final working set sizes.
                // Byetba3 en LRU replacement khales w byewada7 7agm el active wel second wel total.
            }//DONE OS PROJECT
        }
    }
}

void __page_fault_handler_with_buffering(struct Env * curenv, uint32 fault_va)
{
	panic("this function is not required...!!");
}