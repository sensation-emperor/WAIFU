# Import the asynchronous I/O framework for python
import asyncio
# Import the time module to handle time measurements and timestamps
import time
# Import the logging module to output log statements
import logging

# Get the logger instance configured for the Waifu Server
logger = logging.getLogger("WaifuServer")

# Define the Scheduler class to manage delayed execution of proactive reminders
class Scheduler:
    # Constructor method to initialize the scheduler instance
    def __init__(self):
        # Initialize an empty list to store scheduled tasks
        self.tasks = [] # list of dicts: {'trigger_time': float, 'message': str}
        # Flag to keep track of whether the scheduler loop is active
        self.active = True

    # Method to schedule a new task with a specified delay in seconds and a reminder message
    def schedule_task(self, delay_seconds: int, message: str):
        # Calculate the absolute trigger time by adding delay to the current time
        trigger_time = time.time() + delay_seconds
        # Append the new task as a dictionary to our tasks list
        self.tasks.append({'trigger_time': trigger_time, 'message': message})
        # Log the scheduling event with the delay and message details
        logger.info(f"Task scheduled in {delay_seconds}s: '{message}'")

    # Asynchronous method running the background loop checking for due tasks
    async def run_loop(self, brain_client, send_command_callback):
        """
        Background loop to check scheduled tasks.
        send_command_callback: async function that accepts a string prompt
        and generates an LLM response to send down the websocket.
        """
        # Run the loop continuously while the scheduler is active
        while self.active:
            # Get the current time timestamp
            now = time.time()
            # Filter the tasks list to retrieve all tasks whose trigger time is in the past or present
            due_tasks = [t for t in self.tasks if t['trigger_time'] <= now]
            
            # Iterate through each task that is currently due
            for task in due_tasks:
                # Log that the scheduled task is starting execution
                logger.info(f"Executing scheduled task: '{task['message']}'")
                # Remove the executed task from the schedule list
                self.tasks.remove(task)
                
                # Format a system prompt telling the LLM brain to naturally voice the reminder
                prompt = f"[SYSTEM: Execute scheduled proactive task] The user set a reminder: '{task['message']}'. Say something proactive to remind them now."
                try:
                    # Call the callback function to send the proactive prompt down the websocket
                    await send_command_callback(prompt)
                # Catch any errors during the execution callback to prevent loop crashes
                except Exception as e:
                    # Log the exception details
                    logger.error(f"Error executing scheduled task: {e}")
                    
            # Wait for 1 second before checking again to conserve CPU resources
            await asyncio.sleep(1)
            
    # Method to gracefully stop the background loop
    def stop(self):
        # Set the active flag to False to terminate the run_loop on its next iteration
        self.active = False
