## How to run?
- Setup credentials aws
- Run command: python mimamori_generator.py

# Remove the old venv
rm -rf .venv

# Create a new virtual environment
python3 -m venv .venv

# Activate it
source .venv/bin/activate

.venv\Scripts\activate.bat # Windows
 
# Install requirements
pip install -r requirements.txt

  run: |
          cd aws_ai_agents
          npm install
          sls deploy --stage dev ###############################
          chmod +x ./deploy_docker_dev.sh
          ./deploy_docker_dev.sh
          pwd
          pip install -r requirement.txt
          pwd
          python deploy_agent_dev.py

          sls deploy --stage dev ###############################


           chmod +x ./scripts/deploy_docker_dev.sh
          ./scripts/deploy_docker_dev.sh
          pwd
          pip install -r requirements.txt
          pwd
          python scripts/deploy_agent_dev.py# aws_ai_agents_20251223
