select employee_id,department_id, salary, first_value(salary) over (partition by department_id order by salary) first_val from employees;
select employee_id,department_id, salary, last_value(salary) over (partition by department_id order by salary rows between unbounded preceding and unbounded following) last_val from employees;

select department_id,job_id,count(*) nbr from employees group by rollup(department_id, job_id);
select department_id,job_id,count(*) nbr , grouping(department_id),grouping( job_id) from employees group by cube(department_id, job_id);
--1:to
